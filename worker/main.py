import os, uuid, shutil, subprocess, threading, json
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

ROOT=Path(os.getenv("DATA_DIR","/tmp/globaldub"))
ROOT.mkdir(parents=True,exist_ok=True)
MAX_BYTES=int(os.getenv("MAX_UPLOAD_MB","250"))*1024*1024
ALLOWED={".mp4",".mov",".webm",".mkv"}
JOBS={}
LOCK=threading.Lock()
app=FastAPI(title="GlobalDub AI Worker",version="0.1.0")
origins=os.getenv("CORS_ORIGINS","https://beautyaasshop-oss.github.io,http://localhost:8000").split(",")
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in origins],allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["*"])

def binpath(x):
 p=shutil.which(x)
 if not p: raise RuntimeError(f"Missing executable: {x}")
 return p

def cmd(args,stdin=None):
 p=subprocess.run(args,input=stdin,capture_output=True,text=True)
 if p.returncode: raise RuntimeError((p.stderr or p.stdout)[-2500:])
 return p

def setjob(j,**kw):
 with LOCK: JOBS[j].update(kw)

@app.get("/")
def root(): return {"service":"GlobalDub AI Worker","status":"ok","docs":"/docs"}
@app.get("/health")
def health():
 return {"ok":True,"ffmpeg":bool(shutil.which("ffmpeg")),"ffprobe":bool(shutil.which("ffprobe")),"piper":bool(shutil.which("piper")),"whisper_package":__import__("importlib").util.find_spec("faster_whisper") is not None,"translation_package":__import__("importlib").util.find_spec("argostranslate") is not None,"piper_model_configured":bool(os.getenv("PIPER_MODEL"))}

@app.post("/api/dub")
async def create_dub(video:UploadFile=File(...),source_language:str=Form("auto"),target_language:str=Form("ar")):
 ext=Path(video.filename or "").suffix.lower()
 if ext not in ALLOWED: raise HTTPException(400,"Supported: MP4, MOV, WEBM, MKV")
 jid=uuid.uuid4().hex[:12]; folder=ROOT/jid; folder.mkdir()
 dest=folder/("source"+ext); size=0
 try:
  with dest.open("wb") as f:
   while True:
    b=await video.read(1024*1024)
    if not b: break
    size+=len(b)
    if size>MAX_BYTES: raise HTTPException(413,f"Upload exceeds {MAX_BYTES//1048576} MB")
    f.write(b)
 except Exception:
  shutil.rmtree(folder,ignore_errors=True); raise
 with LOCK: JOBS[jid]={"id":jid,"status":"queued","progress":0,"message":"Queued","folder":str(folder),"source":str(dest)}
 threading.Thread(target=process,args=(jid,source_language,target_language),daemon=True).start()
 return {"job_id":jid,"status":"queued"}

def process(jid,src_lang,tgt_lang):
 j=JOBS[jid]; folder=Path(j["folder"])
 try:
  binpath("ffmpeg"); binpath("ffprobe"); binpath("piper")
  from faster_whisper import WhisperModel
  import argostranslate.translate as tr
  modelpath=os.getenv("PIPER_MODEL")
  if not modelpath or not Path(modelpath).exists(): raise RuntimeError("PIPER_MODEL is not configured. Add a Piper ONNX voice model to this worker.")
  wav=folder/"speech.wav"
  setjob(jid,status="processing",progress=8,message="Extracting speech audio")
  cmd(["ffmpeg","-y","-i",j["source"],"-vn","-ac","1","-ar","16000",str(wav)])
  setjob(jid,progress=20,message="Transcribing with faster-whisper")
  wm=WhisperModel(os.getenv("WHISPER_MODEL","small"),device=os.getenv("WHISPER_DEVICE","cpu"),compute_type=os.getenv("WHISPER_COMPUTE_TYPE","int8"))
  segs,info=wm.transcribe(str(wav),language=None if src_lang=="auto" else src_lang,vad_filter=True)
  segs=[{"start":float(s.start),"end":float(s.end),"text":s.text.strip()} for s in segs if s.text.strip()]
  if not segs: raise RuntimeError("No speech detected.")
  setjob(jid,progress=45,message="Translating speech segments")
  translated=[]
  for s in segs:
   s["translated"]=tr.translate(s["text"],info.language,tgt_lang)
   translated.append(s)
  (folder/"transcript.json").write_text(json.dumps({"source_language":info.language,"target_language":tgt_lang,"segments":translated},ensure_ascii=False,indent=2),encoding="utf-8")
  setjob(jid,progress=60,message="Synthesizing translated speech with Piper")
  pieces=[]
  for i,s in enumerate(translated):
   out=folder/f"voice_{i:04d}.wav"
   cmd(["piper","--model",modelpath,"--output_file",str(out)],stdin=s["translated"])
   pieces.append((s,out))
  setjob(jid,progress=78,message="Mixing voice and rendering MP4")
  inputs=["-i",j["source"]]; filters=[]
  for i,(s,p) in enumerate(pieces):
   inputs += ["-i",str(p)]
   delay=max(0,int(s["start"]*1000))
   filters.append(f"[{i+1}:a]adelay={delay}|{delay},volume=1.0[v{i}]")
  labels="".join(f"[v{i}]" for i in range(len(pieces)))
  filters.append(f"{labels}amix=inputs={len(pieces)}:normalize=0[dub]")
  # Preserve original ambience/music quietly under the translated voice.
  filters.append("[0:a]volume=0.16[bg]")
  filters.append("[bg][dub]amix=inputs=2:duration=first:normalize=0[aout]")
  out=folder/"globaldub-output.mp4"
  cmd(["ffmpeg","-y",*inputs,"-filter_complex",";".join(filters),"-map","0:v:0","-map","[aout]","-c:v","libx264","-preset","veryfast","-crf","23","-c:a","aac","-b:a","192k","-shortest",str(out)])
  setjob(jid,status="done",progress=100,message="Dubbed MP4 is ready",output=str(out),source_language=info.language,segments=len(translated))
 except Exception as e:
  setjob(jid,status="error",progress=0,message=str(e))

@app.get("/api/jobs/{jid}")
def get_job(jid):
 j=JOBS.get(jid)
 if not j: raise HTTPException(404,"Job not found (worker restarted or ID invalid)")
 return {k:v for k,v in j.items() if k not in {"folder","source","output"}}|{"download_ready":j.get("status")=="done"}

@app.get("/api/jobs/{jid}/download")
def get_download(jid):
 j=JOBS.get(jid)
 if not j or j.get("status")!="done": raise HTTPException(404,"Result not ready")
 return FileResponse(j["output"],filename="GlobalDub-AI-dubbed.mp4",media_type="video/mp4")
