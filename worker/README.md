# GlobalDub AI Worker (FastAPI)

This API runs a local open-source dubbing pipeline:
1. FFmpeg extracts speech audio.
2. faster-whisper transcribes.
3. Argos Translate translates segment text.
4. Piper TTS synthesizes each translated segment.
5. FFmpeg mixes translated speech with quiet original audio and exports MP4.

## Required configuration
- Python 3.11, FFmpeg + FFprobe, Piper executable.
- `PIPER_MODEL`: absolute path to a Piper .onnx voice model.
- Install the Argos Translate language package matching the requested source/target language codes.
- `CORS_ORIGINS=https://beautyaasshop-oss.github.io`
- Optional: WHISPER_MODEL=small, WHISPER_DEVICE=cpu, WHISPER_COMPUTE_TYPE=int8, MAX_UPLOAD_MB=250.

## Run locally
```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 7860
```

## API
- GET /health
- POST /api/dub (multipart: video, source_language [auto or ISO code], target_language [ISO code])
- GET /api/jobs/{job_id}
- GET /api/jobs/{job_id}/download

## Important limitations
This is an initial single-process worker: job state and temporary files are in memory/local ephemeral storage, so a restart loses active jobs. It is not production multi-tenant hosting. Add authentication, durable queue/storage, cleanup, rate limiting and per-user isolation before public deployment. Whisper CPU processing can be slow. Argos only translates installed language pairs; Darija quality is not guaranteed. Piper voices and their licenses vary.

A free Hugging Face CPU Space may sleep or run out of memory/time on larger videos. No paid API is used, but free compute is limited. YouTube URLs are not downloaded; users must upload a video they are allowed to process.
