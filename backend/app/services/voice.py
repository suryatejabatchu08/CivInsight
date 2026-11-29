"""Reusable on-demand voice helpers for the chat module."""

import base64
import re
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import speech_recognition as sr
from gtts import gTTS
from pydub import AudioSegment


def text_to_speech(text: str, language: str) -> str:
    """Generate base64 MP3 audio using the existing Google text-to-speech flow."""
    text = re.sub(r"\n\s*Sources:.*$", "", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"^\s*(?:#{1,6}|[-*>]|\d+\.)\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"<[^>]+>|[*_`]", "", text).strip()
    if not text:
        raise ValueError("Speech synthesis requires text.")
    audio = BytesIO()
    gTTS(text=text[:5000], lang=language, slow=False, timeout=10).write_to_fp(audio)
    return base64.b64encode(audio.getvalue()).decode("ascii")


def speech_to_text(audio_data: bytes, language: str) -> str:
    """Transcribe WAV directly and use FFmpeg through pydub for other formats."""
    if not audio_data:
        raise ValueError("Speech recognition requires audio.")
    recognizer = sr.Recognizer()
    recognizer.operation_timeout = 10
    if audio_data.startswith(b"RIFF") and audio_data[8:12] == b"WAVE":
        wav_data = BytesIO(audio_data)
    else:
        with TemporaryDirectory() as temporary_dir:
            temporary_audio = Path(temporary_dir) / "recording"
            temporary_audio.write_bytes(audio_data)
            wav_data = AudioSegment.from_file(temporary_audio).export(format="wav")

    with wav_data, sr.AudioFile(wav_data) as source:
        audio = recognizer.record(source)
    speech_language = "en-US" if language == "en" else f"{language}-IN"
    return recognizer.recognize_google(audio, language=speech_language)
