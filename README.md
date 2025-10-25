# Translator API (FastAPI)

This is a minimal FastAPI-based translation service that uses `deep-translator` under the hood.

Quick start (PowerShell on Windows):

1. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

Note: `ffmpeg` must be installed on your system and available on PATH. On Windows, download from https://ffmpeg.org/ and add to PATH. The server uses `ffmpeg` to convert webm blobs to WAV for transcription.

2. Run the app with Uvicorn

```powershell
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Or run directly (equivalent):

```powershell
python main.py
```

3. Open docs

Open http://127.0.0.1:8000/docs in your browser for the interactive API docs.

Example request (PowerShell):

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/translate -Method Post -ContentType 'application/json' -Body '{"text":"Xin chào","source":"vi","target":"en"}'
```

Notes:
- The implementation uses `deep-translator` which may have usage limits or require internet access.
- CORS is enabled for convenience — restrict in production.
