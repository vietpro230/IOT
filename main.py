import speech_recognition as sr
from deep_translator import GoogleTranslator
from functools import lru_cache
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
import json
import asyncio
import tempfile
import os
import uuid
import io
import time
from collections import deque
from pydub import AudioSegment
import soundfile as sf

app = FastAPI(
    title="Vietnamese Translator API",
    description="Real-time Vietnamese to English translation via WebSocket",
    version="1.0.0",
)

# Enable CORS for all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Initialize recognizer and translator (same as your original code)
recognizer = sr.Recognizer()
translator = GoogleTranslator(source='vi', target='en')

# Cache translations to avoid repeated API calls
@lru_cache(maxsize=100)
def cached_translate(text):
    return translator.translate(text)

@app.get("/")
async def read_root():
    """Serve the main HTML page"""
    index_path = static_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "Vietnamese Translator API. Create static/index.html to use the web interface."}

@app.websocket("/ws/audio")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for audio streaming and translation"""
    await websocket.accept()
    session_id = str(uuid.uuid4())
    print(f"🔌 New connection: {session_id}")

    def process_audio_chunk(audio_data: bytes) -> dict:
        """Process complete audio file and return translation"""
        try:
            # Save audio data to temporary webm file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as temp_webm:
                temp_webm.write(audio_data)
                temp_webm_path = temp_webm.name

            # Convert webm to wav using pydub
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_wav:
                temp_wav_path = temp_wav.name

            try:
                # Load WebM audio with pydub
                audio = AudioSegment.from_file(temp_webm_path, format="webm")

                # Convert to wav format with specific parameters for speech recognition
                audio = audio.set_frame_rate(16000)  # 16kHz sample rate
                audio = audio.set_channels(1)        # Mono channel
                audio = audio.set_sample_width(2)    # 16-bit

                # Export as wav
                audio.export(temp_wav_path, format="wav")

            except Exception as e:
                return {
                    "status": "error",
                    "message": f"Audio conversion failed: {str(e)}"
                }

            # Recognize speech from converted wav file
            with sr.AudioFile(temp_wav_path) as source:
                audio_sr = recognizer.record(source)

            # Recognize Vietnamese speech
            try:
                vietnamese_text = recognizer.recognize_google(audio_sr, language="vi-VN")
                print(f"🗣️ Vietnamese: {vietnamese_text}")

                # Check for exit commands
                if vietnamese_text.lower() in ["thoát", "exit", "quit"]:
                    return {
                        "status": "exit",
                        "vietnamese": vietnamese_text,
                        "english": "Goodbye!"
                    }

                # Translate to English
                english_text = cached_translate(vietnamese_text)
                print(f"🌍 English: {english_text}")

                return {
                    "status": "success",
                    "vietnamese": vietnamese_text,
                    "english": english_text
                }

            except sr.UnknownValueError:
                return {
                    "status": "error",
                    "message": "Could not understand audio, please try again."
                }
            except sr.RequestError as e:
                return {
                    "status": "error",
                    "message": f"Could not request results; {e}"
                }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Processing error: {str(e)}"
            }
        finally:
            # Clean up temporary files
            try:
                os.unlink(temp_webm_path)
            except:
                pass
            try:
                os.unlink(temp_wav_path)
            except:
                pass

    try:
        while True:
            # Receive message from client
            message = await websocket.receive()

            if "bytes" in message:
                # Process binary audio data
                audio_data = message["bytes"]
                print(f"📡 Received audio chunk: {len(audio_data)} bytes")

                # Process audio in thread to avoid blocking
                result = await asyncio.to_thread(process_audio_chunk, audio_data)

                # Send result back to client
                await websocket.send_text(json.dumps(result))

                # Close connection if exit command received
                if result.get("status") == "exit":
                    break

            elif "text" in message:
                # Handle text commands
                text_data = json.loads(message["text"])
                command = text_data.get("command")

                if command == "start":
                    await websocket.send_text(json.dumps({
                        "status": "ready",
                        "message": "🎙️ Say something in Vietnamese (say 'thoát' or 'exit' to stop)..."
                    }))
                elif command == "stop":
                    await websocket.send_text(json.dumps({
                        "status": "stopped",
                        "message": "👋 Stream stopped"
                    }))
                    break

    except WebSocketDisconnect:
        print(f"🔌 Connection closed: {session_id}")
    except Exception as e:
        print(f"❌ WebSocket error: {e}")
        await websocket.send_text(json.dumps({
            "status": "error",
            "message": f"Connection error: {str(e)}"
        }))

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Vietnamese Translator Server...")
    print("📱 Open http://127.0.0.1:8000 in your browser")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
