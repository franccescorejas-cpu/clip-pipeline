"""Automated QC for a finished video: black/frozen frames, loudness, flashes, dark-tile glitches, and narration vs script.
usage: python qc.py <video.mp4> [lines.json]   (prints PASS/WARN lines; exit code 1 if anything fails)"""
import sys, json, re, subprocess, difflib, os, tempfile
import numpy as np
vid = sys.argv[1]; lines = sys.argv[2] if len(sys.argv) > 2 else None; bad = 0
def run(args): return subprocess.run(args, capture_output=True, text=True).stderr
def report(ok, msg):
    global bad; print(("PASS " if ok else "FAIL ") + msg); bad += 0 if ok else 1
# 1. black and frozen stretches
e = run(["ffmpeg", "-hide_banner", "-i", vid, "-vf", "blackdetect=d=0.3:pix_th=0.06,freezedetect=n=0.002:d=1.0", "-an", "-f", "null", "-"])
blacks = re.findall(r"black_start:([\d.]+)", e); frozen = re.findall(r"freeze_start: ([\d.]+)", e)
report(not blacks, f"black frames: {blacks or 'none'}"); report(not frozen, f"frozen stretches over 1 s: {frozen or 'none'}")
# 2. loudness (target -14 LUFS for Shorts)
e = run(["ffmpeg", "-hide_banner", "-i", vid, "-af", "ebur128", "-f", "null", "-"]); m = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
lufs = float(m[-1]) if m else 0; report(abs(lufs + 14) <= 1.5, f"loudness {lufs} LUFS (target -14)")
# 3. flashes: big luma jumps; more than 3 in any second is a photosensitivity risk
out = subprocess.run(["ffprobe", "-v", "error", "-f", "lavfi", f"movie={vid.replace(chr(92), '/').replace(':', chr(92) + ':')},signalstats", "-show_entries", "frame_tags=lavfi.signalstats.YAVG", "-of", "csv=p=0"], capture_output=True, text=True).stdout
y = np.array([float(v) for v in out.split() if v.replace(".", "", 1).isdigit()]); jumps = np.where(np.abs(np.diff(y)) > 40)[0] / 30.0 if len(y) else np.array([])
worst = max([np.sum((jumps >= s) & (jumps < s + 1)) for s in np.arange(0, (len(y) / 30) + 1, .5)] or [0])
report(worst <= 3, f"flash jumps per second (max) = {worst}")
# 3b. tile dropouts (WARN only): a block region much darker than BOTH neighbouring frames (GPU capture race -> dark rectangles)
W, H, B = 120, 216, 12
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", vid, "-vf", f"scale={W}:{H}", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32); bk = fr.reshape(len(fr), H // B, B, W // B, B).mean((2, 4))
dk = np.minimum(bk[:-2] - bk[1:-1], bk[2:] - bk[1:-1]); hit = [round((i + 1) / 30, 2) for i in range(len(dk)) if (dk[i] > 8).sum() >= 20]
# Warning only: glow pulses and flicker effects trip this too. The strict check is tilecheck.py on the raw render.
print(("PASS " if not hit else "WARN ") + f"darker-than-neighbours frames: {len(hit)}" + (f" at {hit[:10]}{' ...' if len(hit) > 10 else ''} s (look by eye; pulses/flicker are fine)" if hit else ""))
# 4. narration vs script
if lines:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from studio_config import use_clipper; use_clipper(); import clipper
    tmp = os.path.join(tempfile.gettempdir(), "_qc16k.wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-ac", "1", "-ar", "16000", tmp], check=True)
    import wave
    with wave.open(tmp) as w: a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768
    heard = re.sub(r"[^a-z ]", " ", " ".join(x["w"] for x in clipper.transcribe(a)).lower()).split()
    script = re.sub(r"[^a-z ]", " ", " ".join(l[0] for l in json.load(open(lines, encoding="utf-8"))).lower().replace("min-it", "minute").replace("minnit", "minute")).split()
    r = difflib.SequenceMatcher(None, script, heard).ratio(); report(r >= .9, f"narration matches script: {r:.2%}")
print("QC", "OK" if not bad else f"{bad} problem(s)"); sys.exit(1 if bad else 0)
