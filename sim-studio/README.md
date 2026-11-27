# Sim Studio

Makes "what if" simulation videos entirely with code: a Three.js scene rendered frame by frame in headless Chromium, an original sound design, and a voiceover from the free Kokoro voice model.

## One-time setup
```bash
cd sim-studio
npm install                       # three.js and fonts
pip install numpy soundfile kokoro-onnx
mkdir -p voice/models && cd voice/models
B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
curl -LO $B/kokoro-v1.0.onnx && curl -LO $B/voices-v1.0.bin
```
Rendering also needs `ffmpeg` and Playwright with Chromium.

## Make SIM #001
```bash
cd sim-studio && mkdir -p out
python3 audio001.py out/sim001.wav                              # music and sound effects
node render.js sims/sim001.html out/sim001_video.mp4 30         # 1080×1920 video, ~7 min on CPU
cd voice && python3 sim001_v3.py energetic ../out/sim001.wav ../out/mix.wav   # or: deep
cd ../out && ffmpeg -i sim001_video.mp4 -i mix.wav -c:v copy -af loudnorm=I=-14:TP=-1.5 -c:a aac -b:a 192k -shortest SIM001.mp4
```
Preview single frames: `node render.js sims/sim001.html out/prev --preview=0,6,23`

## Files
| File | What it does |
|---|---|
| `sims/sim001.html` | The scene, landmarks, overlay and timing. Exposes `renderAt(t)` |
| `render.js` | Renders each frame and pipes it to ffmpeg |
| `audio001.py` | Drone, a tick per doubling, a whoosh and boom per landmark, an end sting |
| `voice/sim001_v3.py` | Timed voiceover lines that lower the music while speaking |
| `voice/samples.py` | Voice samples, including custom blends |

## Notes
- The free voice reads clearly but can't act out emotion. ElevenLabs is the planned upgrade.
- Splitting lines into separate pieces and shifting pitch per word sounded unnatural (v2), so v3 speaks whole sentences in one pass.

## Engine v2 (`engine/`), used from EP003 on
- `core.js`: renderer plus cinematic post-processing (bloom, depth of field, vignette, grain, flash, chromatic aberration), eased camera keyframes, holographic panels
- `sim.js`: **Sim**, the recurring character, with jointed arms and legs, eyes with lids, eyebrows, five mouth shapes and natural blinking
- `earth.js`: procedural planet surface and a quarter-cut Earth showing its real layer proportions

Episode pipeline (EP003):
```bash
python3 ep003_audio.py out/ep003_music.wav                                   # original score and sound effects
python3 voice/narrate.py sims/ep003.voice.json out/ep003_music.wav out/ep003_mix.wav   # voice and ducking (also writes _vo.wav)
python3 captions.py out/ep003_mix_vo.wav out/ep003_words.json                 # word timings for captions
node render.js sims/ep003.html out/ep003_video.mp4 30                         # about 20 min on CPU
ffmpeg -i out/ep003_video.mp4 -i out/ep003_mix.wav -c:v copy -af loudnorm=I=-14:TP=-1.5 -c:a aac -b:a 192k -shortest EP003.mp4
```
