"""Private OLE speech adapter. No recordings/transcripts on disk or in request logs."""
import base64
import binascii
import hmac
import io
import os
import subprocess
import threading
import wave
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

model = None
busy = threading.Lock()


@asynccontextmanager
async def lifespan(app):
    global model
    from faster_whisper import WhisperModel
    model = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=2, num_workers=1)
    probe = io.BytesIO()
    with wave.open(probe, "wb") as audio:
        audio.setnchannels(1); audio.setsampwidth(2); audio.setframerate(16000); audio.writeframes(b"\0\0" * 16000)
    probe.seek(0)
    segments, _ = model.transcribe(probe, language="en", beam_size=1, vad_filter=True)
    list(segments)  # readiness includes real decode/VAD, not just loading the model weights
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


def authorized(authorization: str = Header("")):
    key = os.environ.get("AUDIO_WORKER_KEY", "")
    if not key or not hmac.compare_digest(authorization, "Bearer " + key):
        raise HTTPException(401, "Unauthorized")


class Audio(BaseModel):
    model_config = ConfigDict(extra="forbid")
    audio: str = Field(max_length=900000, repr=False)


class Speech(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=600, repr=False)


@app.get("/health")
def health():
    if model is None:
        raise HTTPException(503, "Speech model warming")
    return {"ready": True, "stt": "faster-whisper/base.en/cpu-int8", "tts": "espeak-ng", "language": "en"}


@app.post("/transcribe", dependencies=[Depends(authorized)])
def transcribe(body: Audio):
    try:
        raw = base64.b64decode(body.audio, validate=True)
        with wave.open(io.BytesIO(raw), "rb") as audio:
            if audio.getnchannels() != 1 or audio.getsampwidth() != 2 or audio.getframerate() != 16000 or not 8000 <= audio.getnframes() <= 320000:
                raise ValueError()
            if len(audio.readframes(audio.getnframes())) != audio.getnframes() * 2:
                raise ValueError()
    except (binascii.Error, wave.Error, EOFError, ValueError):
        raise HTTPException(422, "Use 0.5–20 seconds of mono 16 kHz PCM WAV")
    if not busy.acquire(blocking=False):
        raise HTTPException(503, "Speech engine busy; try again")
    try:
        segments, _ = model.transcribe(io.BytesIO(raw), language="en", beam_size=1, vad_filter=True,
                                      condition_on_previous_text=False)
        text = " ".join(s.text.strip() for s in segments if s.no_speech_prob < 0.6 and s.avg_logprob > -1.0)
        return {"text": text[:1200]}
    finally:
        busy.release()


@app.post("/speak", dependencies=[Depends(authorized)])
def speak(body: Speech):
    # Text goes through stdin, never a shell or filename/command argument.
    result = subprocess.run(["espeak-ng", "--stdout", "-v", "en", "-s", "165", "--stdin"],
                            input=body.text.encode(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            timeout=15, check=True)
    # eSpeak stdout uses streaming WAV length sentinels; rewrite a finite header for browsers/STT.
    with wave.open(io.BytesIO(result.stdout), "rb") as source:
        params, frames = source.getparams(), source.readframes(22050 * 60)
    output = io.BytesIO()
    with wave.open(output, "wb") as target:
        target.setparams(params)
        target.writeframes(frames)
    return {"audio": base64.b64encode(output.getvalue()).decode(), "mime": "audio/wav"}
