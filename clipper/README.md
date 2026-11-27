# Clip Harbor engine

Turns a long stream VOD into ranked vertical clips with word-by-word captions and a hook bar on top.

```bash
python3 clipper.py all VOD.mp4 --out work/ --top 5                         # blurred-background layout
python3 clipper.py all VOD.mp4 --out work/ --layout facecam --cam 1500,40,380,300   # facecam on top
```

**How it picks moments:** speech is transcribed locally (Parakeet, with word timings). Then 15–45 s windows that start on a sentence are scored by loudness spikes above the streamer's normal level, the loudness of the first 3 seconds, speech rate, and reaction words ("no way", "let's go", "bro"…). The best windows that don't overlap become clips.

**Output per clip:** `clipNN.mp4` (1080×1920, captions with the current word in yellow, loudness at -14 LUFS), plus `clips.json` with times, scores and the suggested hook.

## Setup
```bash
pip install sherpa-onnx numpy && sudo apt install ffmpeg fonts-inter
mkdir -p models && cd models
B=https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models
curl -LO $B/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2 && tar xjf sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2
curl -LO $B/silero_vad.onnx
```

## Tested
On a 67 s fake stream (`test/make_fake_stream.py`) it ranked the two hype moments first. It hasn't run on a real VOD yet, because Twitch and YouTube are blocked in the build environment.

## Next
- Download VODs and clips from Twitch (needs network access approval)
- Use Twitch chat spikes as a signal
- Use AI to write the hook text (needs an API key)
- A review page to approve clips, then scheduled posting
