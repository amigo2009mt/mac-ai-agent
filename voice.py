
import os
import subprocess
import tempfile
from pathlib import Path

import sounddevice as sd
from scipy.io.wavfile import write
from openai import OpenAI

class VoiceIO:
    def __init__(self, client, stt_model="gpt-4o-mini-transcribe"):
        self.client = client
        self.stt_model = stt_model
        self.sample_rate = 16000

    def record(self, seconds=8):
        print(f"\n🎙️ Listening for up to {seconds}s...")
        audio = sd.rec(int(seconds * self.sample_rate),
                       samplerate=self.sample_rate,
                       channels=1,
                       dtype="int16")
        sd.wait()
        fd, name = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        write(name, self.sample_rate, audio)
        return Path(name)

    def transcribe(self, wav_path):
        with open(wav_path, "rb") as f:
            result = self.client.audio.transcriptions.create(
                model=self.stt_model,
                file=f
            )
        return getattr(result, "text", "").strip()

    def speak(self, text):
        # macOS built-in speech: no extra cloud TTS dependency.
        # Voice/rate can be customized later.
        safe = text.replace("\x00", " ")
        subprocess.run(["say", "-r", "185", safe[:4000]], check=False)

    def listen_once(self, seconds=8):
        wav = self.record(seconds)
        try:
            text = self.transcribe(wav)
            print(f"🗣️ You > {text}")
            return text
        finally:
            try:
                wav.unlink()
            except OSError:
                pass
