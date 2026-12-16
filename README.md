# GlobalDub AI

Public frontend for a free/open-source video dubbing platform.

## Current deployment scope
- Responsive landing page and studio UI.
- Local MP4/MOV/WEBM browser preview.
- YouTube URL validation and official no-cookie embed preview only.
- Language selector includes Arabic and Moroccan Darija.
- No fake AI processing: transcription, translation, voice generation and MP4 export are not enabled in this static frontend.

## Next required component
Deploy a secured backend worker for faster-whisper, a suitable open translation model, Piper/compatible multilingual TTS and FFmpeg. Do not expose worker credentials in browser code. YouTube links are not downloaded or scraped; users must upload media they own or are authorized to process.

## Deploy with GitHub Pages
Repository Settings → Pages → Build and deployment → Source: GitHub Actions. The workflow in .github/workflows/pages.yml publishes index.html.
