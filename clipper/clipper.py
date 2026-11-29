#!/usr/bin/env python3
"""Clip Harbor engine: long video in, ranked vertical clips with captions out.

  python3 clipper.py find  VIDEO --out work/            # transcribe + score -> work/candidates.json
  python3 clipper.py cut   VIDEO --out work/ [--layout fit|crop|facecam] [--top 5]
  python3 clipper.py all   VIDEO --out work/ ...        # both

Layouts (1080x1920):
  fit      whole frame scaled to width, blurred copy fills the background
  crop     center crop to 9:16
  facecam  facecam region on top, gameplay below (set --cam x,y,w,h in source pixels)
"""
import argparse, json, os, re, subprocess, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8")
VAD = os.path.join(HERE, "models", "silero_vad.onnx")
FONT = "Inter Black"
SR = 16000

# words that tend to mark a reaction worth clipping
HYPE = re.compile(r"\b(no way|what|oh my god|omg|bro|let'?s go|crazy|insane|wait|dude|holy|yo+|yes+|no+|chat|bruh|wtf|clutch|lmao|haha+|why|how)\b", re.I)


def sh(cmd):
    subprocess.run(cmd, check=True)


def probe(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", video],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    return j["streams"][0]["width"], j["streams"][0]["height"], float(j["format"]["duration"])


def load_audio(video, work):
    wav = os.path.join(work, "audio16k.wav")
    if not os.path.exists(wav):
        sh(["ffmpeg", "-v", "error", "-y", "-i", video, "-ac", "1", "-ar", str(SR), wav])
    with wave.open(wav) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768
    return a


def transcribe(a):
    """Words with start/end times, using VAD segments + Parakeet token timestamps."""
    import sherpa_onnx
    rec = sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=f"{MODEL}/encoder.int8.onnx", decoder=f"{MODEL}/decoder.int8.onnx",
        joiner=f"{MODEL}/joiner.int8.onnx", tokens=f"{MODEL}/tokens.txt",
        model_type="nemo_transducer", num_threads=4)
    cfg = sherpa_onnx.VadModelConfig()
    cfg.silero_vad.model = VAD
    cfg.silero_vad.min_silence_duration = 0.35
    cfg.silero_vad.max_speech_duration = 20
    cfg.sample_rate = SR
    vad = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=120)
    words = []
    win = cfg.silero_vad.window_size
    i = 0
    segs = []
    while i < len(a):
        vad.accept_waveform(a[i:i + win]); i += win
        while not vad.empty():
            segs.append((vad.front.start, np.array(vad.front.samples))); vad.pop()
    vad.flush()
    while not vad.empty():
        segs.append((vad.front.start, np.array(vad.front.samples))); vad.pop()
    for start, samples in segs:
        s = rec.create_stream(); s.accept_waveform(SR, samples); rec.decode_stream(s)
        r = s.result
        toks, ts = list(r.tokens), list(r.timestamps)
        off = start / SR
        cur = None
        for j, (tok, t0) in enumerate(zip(toks, ts)):
            t1 = ts[j + 1] if j + 1 < len(ts) else len(samples) / SR
            if tok.startswith(("▁", " ")) or cur is None:
                if cur: words.append(cur)
                cur = {"w": tok.lstrip("▁ "), "s": off + t0, "e": off + t1}
            else:
                cur["w"] += tok; cur["e"] = off + t1
        if cur: words.append(cur)
    return [w for w in words if w["w"].strip()]


def loudness(a, hop=0.25):
    n = int(SR * hop)
    frames = a[: len(a) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-6)
    return db, hop


def score_windows(words, db, hop, dur, min_len=15, max_len=45):
    """Slide windows that start/end at sentence-ish boundaries; score loudness spikes, speech rate, hype words."""
    base = np.median(db)
    spikes = np.clip(db - (base + 6), 0, None)          # how far above the usual level
    cands = []
    starts = [w["s"] for i, w in enumerate(words) if i == 0 or w["s"] - words[i - 1]["e"] > 0.5 or re.search(r"[.!?]$", words[i - 1]["w"])]
    for s0 in starts:
        for L in (min_len, 25, 35, max_len):
            s1 = min(s0 + L, dur)
            ws = [w for w in words if s0 <= w["s"] < s1]
            if len(ws) < 8: continue
            # end on a word boundary
            s1 = ws[-1]["e"] + 0.3
            text = " ".join(w["w"] for w in ws)
            sp = spikes[int(s0 / hop): int(s1 / hop)]
            peak = float(sp.max()) if len(sp) else 0
            energy = float(sp.mean()) if len(sp) else 0
            rate = len(ws) / (s1 - s0)
            hype = len(HYPE.findall(text))
            excl = text.count("!") + text.count("?")
            # a strong first 3 seconds matters most (the hook)
            first = spikes[int(s0 / hop): int((s0 + 3) / hop)]
            hook = float(first.max()) if len(first) else 0
            score = 1.2 * peak + 2.0 * energy + 0.6 * rate + 0.8 * hype + 0.4 * excl + 0.8 * hook
            cands.append({"start": round(s0, 2), "end": round(s1, 2), "score": round(score, 3),
                          "text": text, "hook": best_hook(ws)})
    cands.sort(key=lambda c: -c["score"])
    picked = []
    for c in cands:   # non-overlapping best
        if all(c["end"] <= p["start"] or c["start"] >= p["end"] for p in picked):
            picked.append(c)
    return picked


def best_hook(ws):
    """Pick a short, punchy line for the title bar: prefer an exclamation or question near the start."""
    text = " ".join(w["w"] for w in ws)
    sents = re.split(r"(?<=[.!?])\s+", text)
    sents = [s for s in sents if 2 <= len(s.split()) <= 9] or [" ".join(text.split()[:7])]
    sents.sort(key=lambda s: (-(s.endswith("!") or s.endswith("?")), -len(HYPE.findall(s)), len(s)))
    return sents[0].upper()


def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def write_ass(words, c, path, hook):
    """Word-by-word captions, 1–3 words per card, current word highlighted yellow; hook bar on top."""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,3,2,60,60,470,1
Style: Hook,{FONT},64,&H00FFFFFF,&H00FFFFFF,&H00000000,&HC8000000,1,0,0,0,100,100,0,0,3,18,0,8,70,70,150,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    ws = [w for w in words if c["start"] <= w["s"] < c["end"]]
    chunks, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) == 3 or re.search(r"[.!?,]$", w["w"]) or len(" ".join(x["w"] for x in cur)) > 14:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    flat = [(ch, i) for ch in chunks for i in range(len(ch))]
    for n, (ch, i) in enumerate(flat):
        w = ch[i]
        s = w["s"] - c["start"]
        nxt = flat[n + 1][0][flat[n + 1][1]]["s"] - c["start"] if n + 1 < len(flat) else 1e9
        e = min((ch[i + 1]["s"] if i + 1 < len(ch) else ch[-1]["e"] + 0.15) - c["start"], nxt)
        if True:
            parts = []
            for j, x in enumerate(ch):
                word = re.sub(r"[{}\\]", "", x["w"]).upper()
                parts.append(("{\\c&H33D1FF&\\fscx108\\fscy108}" + word + "{\\c&HFFFFFF&\\fscx100\\fscy100}") if j == i else word)
            pop = "{\\t(0,80,\\fscx104\\fscy104)\\t(80,160,\\fscx100\\fscy100)}" if i == 0 else ""
            lines.append(f"Dialogue: 0,{ass_time(max(s,0))},{ass_time(max(e,s+.05))},Cap,,0,0,0,,{pop}{' '.join(parts)}")
    dur = c["end"] - c["start"]
    lines.append(f"Dialogue: 1,{ass_time(0)},{ass_time(dur)},Hook,,0,0,0,,{re.sub(r'[{}]', '', hook)}")
    open(path, "w").write(head + "\n".join(lines) + "\n")


def vf_for(layout, W, H, cam=None):
    if layout == "crop":
        return f"crop=ih*9/16:ih,scale=1080:1920"
    if layout == "facecam" and cam:
        x, y, w, h = cam
        return (f"split=2[a][b];[a]crop={w}:{h}:{x}:{y},scale=1080:768:force_original_aspect_ratio=increase,crop=1080:768[top];"
                f"[b]crop=ih*1080/1152:ih,scale=1080:1152[bot];[top][bot]vstack")
    # fit: blurred background + full frame scaled to width
    return ("split=2[bg][fg];[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:2,eq=brightness=-0.12[bgb];"
            "[fg]scale=1080:-2[fgs];[bgb][fgs]overlay=(W-w)/2:(H-h)/2")


def cut(video, cands, words, work, layout, top, cam):
    W, H, _ = probe(video)
    outs = []
    for n, c in enumerate(cands[:top], 1):
        ass = os.path.join(work, f"clip{n:02d}.ass")
        write_ass(words, c, ass, c["hook"])
        out = os.path.join(work, f"clip{n:02d}.mp4")
        vf = vf_for(layout, W, H, cam) + f",ass={ass}"
        sh(["ffmpeg", "-v", "error", "-y", "-ss", str(c["start"]), "-to", str(c["end"]), "-i", video,
            "-filter_complex", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            "-af", "loudnorm=I=-14:TP=-1.5", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out])
        c["file"] = os.path.basename(out); outs.append(c)
        print(f"clip{n:02d}  {c['start']:7.1f}-{c['end']:7.1f}  score {c['score']:.2f}  {c['hook']}")
    json.dump(outs, open(os.path.join(work, "clips.json"), "w"), indent=1)
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["find", "cut", "all"])
    ap.add_argument("video"); ap.add_argument("--out", default="work")
    ap.add_argument("--layout", default="fit", choices=["fit", "crop", "facecam"])
    ap.add_argument("--cam", help="facecam box x,y,w,h in source pixels")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--min", type=float, default=15); ap.add_argument("--max", type=float, default=45)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    wj, cj = os.path.join(a.out, "words.json"), os.path.join(a.out, "candidates.json")
    if a.cmd in ("find", "all"):
        audio = load_audio(a.video, a.out)
        words = transcribe(audio); json.dump(words, open(wj, "w"))
        db, hop = loudness(audio)
        _, _, dur = probe(a.video)
        cands = score_windows(words, db, hop, dur, a.min, a.max)
        json.dump(cands, open(cj, "w"), indent=1)
        print(f"{len(words)} words, {len(cands)} candidate clips")
    if a.cmd in ("cut", "all"):
        words, cands = json.load(open(wj)), json.load(open(cj))
        cam = [int(x) for x in a.cam.split(",")] if a.cam else None
        cut(a.video, cands, words, a.out, a.layout, a.top, cam)


if __name__ == "__main__":
    main()
