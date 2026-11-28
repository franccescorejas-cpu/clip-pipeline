# ElevenLabs line synthesis. The API key is NOT stored here: in this cloud environment the network proxy
# injects it for api.elevenlabs.io (saved through Claude's secure credential form). On your own computer,
# set ELEVENLABS_API_KEY instead.
# Script lines may contain direction tags, e.g. "[excited] You're bigger than the ENTIRE Earth!"
import os, json, urllib.request, io
import numpy as np, soundfile as sf

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_44100"

def synth(text, voice_id, model="eleven_v3", stability=.4, style=.3, similarity=.8, speed=1.0):
    body = {"text": text, "model_id": model,
            "voice_settings": {"stability": stability, "similarity_boost": similarity, "style": style, "speed": speed}}
    req = urllib.request.Request(API.format(voice=voice_id), data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Accept": "audio/pcm",
                                          "xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "injected-by-proxy")})
    with urllib.request.urlopen(req, timeout=120) as r:
        pcm = np.frombuffer(r.read(), dtype="<i2").astype(np.float32) / 32768
    return pcm, 44100
