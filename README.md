# GlobalDub AI

Public frontend for a free/open-source video dubbing platform.

## Live frontend
https://beautyaasshop-oss.github.io/GlobalDub-AI/

## Frontend capabilities
- Responsive studio UI.
- Local MP4/MOV/WEBM browser preview.
- YouTube URL validation and official no-cookie embed preview only.
- Language choices include Arabic and Moroccan Darija.
- The Studio can submit a local video to a separately deployed worker and poll its job status.

## Open-source worker added
The FastAPI processing worker source is in `worker/`:
- `worker/main.py`: upload API, background job, Whisper transcription, Argos translation, Piper TTS, FFmpeg MP4 render.
- `worker/requirements.txt`: Python dependencies.
- `worker/Dockerfile`: container build.
- `worker/README.md`: configuration and API documentation.

### Worker deployment is still required
GitHub Pages is static hosting and cannot run Python, Whisper, Piper or FFmpeg. The worker must be deployed separately on a Docker-capable host. It requires:
1. FFmpeg and FFprobe.
2. A Piper executable and a compatible licensed `.onnx` voice model configured as `PIPER_MODEL`.
3. Argos Translate language packages for each language pair.
4. CORS allowlist including `https://beautyaasshop-oss.github.io`.
5. A public HTTPS worker URL, entered in the Studio's “Dubbing worker URL” field.

The current worker is an initial single-process implementation. Jobs are in memory and temporary files are ephemeral; it is not production-ready for public multi-user use. Add authentication, durable queue/storage, cleanup, rate limits and per-user isolation before public exposure.

## Free-tier and model limitations
No paid AI API is used. Free CPU hosting can sleep, run slowly, or run out of memory/time on longer videos. faster-whisper CPU inference is slow; Argos only works for installed language pairs; Moroccan Darija quality is not guaranteed; Piper voice coverage and licenses vary. No unlimited free GPU processing is promised.

YouTube URLs are preview-only. This app does not download or scrape YouTube media. Upload only videos you own or are authorized to process.
