# EP010 "Anesthesia Doesn't Actually Put You to Sleep": pick takes -> plan -> words (+word cues) -> render segments (optional motion blur) -> final.
# Motion blur: set MB=4 to render 4 sub-frames per frame and blend them (4x render time; use on the GPU PC).
import sys, json, subprocess, os, re, urllib.parse, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from studio_config import ep, out_path, sh, render, use_clipper
from tilecheck import black_tiles
D = ep("ep010"); SR = 48000; FPS = 30; step = sys.argv[1]
LINES = json.load(open(f"{HERE}/lines.json", encoding="utf-8"))
# prepared assets (voice, score, word timings, plan) ship with the repo so the GPU PC can render without the cloud tools
import shutil
for f in ("vo.wav", "music.wav", "words.json", "plan.json", "pick.json"):
    src = os.path.join(HERE, "work", f)
    if os.path.exists(src) and not os.path.exists(os.path.join(D, f)): shutil.copy(src, D)
def load(p):
    a, sr = sf.read(p); a = a if a.ndim == 1 else a.mean(1); a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
    nz = np.where(np.abs(a) > .015)[0]; return a[max(nz[0] - 5760, 0):nz[-1] + 1200]
norm = lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower().replace("min-its", "minutes").replace("minnit", "minute").replace("min-it", "minute")).split()
NUM = {"8": "eight", "20": "twenty", "30": "thirty", "18": "eighteen", "70": "seventy", "1": "one"}
if step == "pick":
    use_clipper(); import clipper, difflib
    pick = {}
    for i, (txt, ex) in enumerate(LINES):
        best = None
        for sd in (7, 11):
            p = f"{D}/vo/l{i:02d}_s{sd}.wav"
            if not os.path.exists(p): continue
            a = load(p); a16 = np.interp(np.arange(int(len(a) * 16000 / SR)) * SR / 16000, np.arange(len(a)), a).astype(np.float32)
            heard = " ".join(w["w"] for w in clipper.transcribe(a16)); hw = [NUM.get(w, w) for w in norm(heard)]
            score = difflib.SequenceMatcher(None, norm(txt), hw).ratio(); print(i, sd, round(score, 3), round(len(a) / SR, 2), heard)
            if best is None or score > best[0] + .02: best = (score, sd)
        pick[i] = best[1]
    json.dump(pick, open(f"{D}/pick.json", "w")); print(pick)
if step == "plan":
    pick = json.load(open(f"{D}/pick.json"))
    GAP = [.45, .4, .45, .35, .4, .45, .45, .5, 0]
    t = .3; lines = []; v = []
    for i in range(len(LINES)):
        a = load(f"{D}/vo/l{i:02d}_s{pick[str(i)]}.wav"); lines.append([round(t, 3), round(t + len(a) / SR, 3)]); v.append((t, a)); t += len(a) / SR + GAP[i]
    T = t + 1.2; vo = np.zeros(int(T * SR))
    for s, a in v: vo[int(s * SR):int(s * SR) + len(a)] += a / np.abs(a).max()
    sf.write(f"{D}/vo.wav", vo * .9, SR); json.dump({"lines": lines, "T": T}, open(f"{D}/plan.json", "w")); print(lines, T)
if step == "words":   # script words with times: Parakeet timings per line, aligned to the script text (fallback: spread by length)
    use_clipper(); import clipper, difflib
    P = json.load(open(f"{D}/plan.json")); vo, _ = sf.read(f"{D}/vo.wav"); out = []
    for (a, b), (txt, _) in zip(P["lines"], LINES):
        seg = vo[int(a * SR):int(b * SR)]; a16 = np.interp(np.arange(int(len(seg) * 16000 / SR)) * SR / 16000, np.arange(len(seg)), seg).astype(np.float32)
        heard = clipper.transcribe(a16); sw = txt.split(); sn = [norm(w)[0] if norm(w) else "" for w in sw]; hn = [(norm(w["w"]) or [""])[0] for w in heard]
        tm = [None] * len(sw)
        for blk in difflib.SequenceMatcher(None, sn, hn).get_matching_blocks():
            for k in range(blk.size): h = heard[blk.b + k]; tm[blk.a + k] = (a + h["s"], a + h["e"])
        # fill gaps by interpolating between known neighbours, weighted by word length
        known = [i for i, x in enumerate(tm) if x]; lo_t = a + (heard[0]["s"] if heard else 0); hi_t = a + (heard[-1]["e"] if heard else b - a)
        i = 0
        while i < len(sw):
            if tm[i]: i += 1; continue
            j = i
            while j < len(sw) and not tm[j]: j += 1
            t0 = tm[i - 1][1] if i > 0 else lo_t; t1 = tm[j][0] if j < len(sw) else hi_t; L = [len(w) + 1 for w in sw[i:j]]; acc = t0
            for k, l in zip(range(i, j), L): d = (t1 - t0) * l / sum(L); tm[k] = (acc, acc + d); acc += d
            i = j
        out += [{"w": w, "s": round(s0, 3), "e": round(e0, 3)} for w, (s0, e0) in zip(sw, tm)]
        print(round(a, 2), txt, "| heard:", " ".join(h["w"] for h in heard), "| matched", len(known), "/", len(sw))
    json.dump(out, open(f"{D}/words.json", "w"))
P = json.load(open(f"{D}/plan.json")) if os.path.exists(f"{D}/plan.json") else None
if P:
    L, T = P["lines"], P["T"]; st = lambda i: 0 if i == 0 else L[i][0]
    NAMES = [(0, "hook"), (1, "sleep"), (2, "surgery"), (3, "receptor"), (4, "normal"), (5, "propofol"), (6, "network"), (7, "gap"), (8, "end")]
    # word cues: visual events fire on the exact spoken word (times relative to the segment start)
    CUEWORDS = {"hook": {"not": "doesn", "sleep": "sleep"}, "sleep": {"busy": "busy", "noise": "noise", "wake": "wake"}, "surgery": {"cut": "cut", "nothing": "nothing"},
                "receptor": {"propofol": "propofol", "switch": "switch", "gaba": "gaba"}, "normal": {"calm": "calm", "split": "split"},
                "propofol": {"wedges": "wedges", "chloride": "chloride", "quiet": "quiet"}, "network": {"billions": "billions", "talking": "talking"},
                "gap": {"cycles": "cycles", "time": "time", "gap": "gap"}, "end": {"coma": "coma", "sleep": "sleep"}}
    WORDS = json.load(open(f"{D}/words.json")) if os.path.exists(f"{D}/words.json") else []
    def cues_for(name, a, b):
        out = {}
        for key, w in CUEWORDS.get(name, {}).items():
            hit = [x for x in WORDS if a - .05 <= x["s"] < b and re.sub(r"[^a-z]", "", x["w"].lower()).startswith(w)]
            if hit: out[key] = round(hit[0]["s"] - a, 3)
        return out
    SHOTS = [(st(i), (T if k == len(NAMES) - 1 else st(NAMES[k + 1][0])), n, i) for k, (i, n) in enumerate(NAMES)]

def clean_ass(words, TC, path):   # cinematic captions: short white phrases, no highlight, soft shadow
    fmt = lambda x: f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: C,Inter Bold,66,&H00FFFFFF,&H00FFFFFF,&H50000000,&H96000000,-1,0,0,0,100,100,0,0,1,2.2,4,2,90,90,560,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 4 or w["w"][-1] in ".,?!" or len(" ".join(x["w"] for x in cur)) > 22: chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    ev = []
    for i, ch in enumerate(chunks):
        s0 = ch[0]["s"]; e0 = min(ch[-1]["e"] + .25, chunks[i + 1][0]["s"] if i + 1 < len(chunks) else TC)
        txt = " ".join(x["w"] for x in ch).rstrip(",")
        ev.append(f"Dialogue: 0,{fmt(s0)},{fmt(e0)},C,,0,0,0,,{{\\fad(60,60)}}{txt}")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")   # libass expects UTF-8 (Windows default is cp1252)
if step == "render":
    os.makedirs(f"{D}/seg", exist_ok=True); only = sys.argv[2:]
    for k, (a, b, n, li) in enumerate(SHOTS):
        if only and str(k) not in only: continue
        d = round(b - a, 3); q = urllib.parse.quote(json.dumps(cues_for(n, a, b), separators=(",", ":"))); MB = int(os.environ.get("MB", "1"))
        if MB > 1:
            render(f"sims/ep010.html?seg={n}&dur={d}&cues={q}", f"{D}/seg/{k:02d}_raw.mp4", FPS * MB)
            sh(f'ffmpeg -v error -y -i {k:02d}_raw.mp4 -vf "tmix=frames={MB},select=not(mod(n\\,{MB})),setpts=N/{FPS}/TB" -r {FPS} -c:v libx264 -crf 16 -pix_fmt yuv420p {k:02d}.mp4', cwd=f"{D}/seg")
        else: render(f"sims/ep010.html?seg={n}&dur={d}&cues={q}", f"{D}/seg/{k:02d}.mp4", FPS)
        raw = f"{D}/seg/{k:02d}_raw.mp4" if MB > 1 else f"{D}/seg/{k:02d}.mp4"; bad = black_tiles(raw, FPS * MB)
        if bad: sys.exit(f"FAIL seg {k} {n}: black-tile glitch frames at {bad[:12]} s (raw time). Do not use this render.")
        print("seg", k, n, d, cues_for(n, a, b), "tiles OK", flush=True)
if step == "final":
    cut = sys.argv[2] if len(sys.argv) > 2 else "full"
    DROP = []
    keep = [(k, s) for k, s in enumerate(SHOTS) if s[2] not in DROP]
    open(f"{D}/seg/list_{cut}.txt", "w").write("".join(f"file '{D}/seg/{k:02d}.mp4'\n" for k, _ in keep))
    sh(f"ffmpeg -v error -y -f concat -safe 0 -i {D}/seg/list_{cut}.txt -c copy {D}/video_{cut}.mp4")
    # time map: original time -> cut time
    segs = []; acc = 0.
    for k, (a, b, n, li) in keep: segs.append((a, b, acc)); acc += b - a
    TC = acc
    vo, _ = sf.read(f"{D}/vo.wav"); mu, _ = sf.read(f"{D}/music.wav"); N = int(TC * SR); outv = np.zeros(N); outm = np.zeros(N)
    for a, b, o in segs:
        s0, s1 = int(a * SR), int(b * SR); n = s1 - s0; outv[int(o * SR):int(o * SR) + n] = vo[s0:s1][:max(0, N - int(o * SR))]; outm[int(o * SR):int(o * SR) + n] = mu[s0:s1][:max(0, N - int(o * SR))]
    env = np.convolve(np.abs(outv), np.ones(4800) / 4800, "same"); env = np.clip(env / (env.max() * .25), 0, 1); env = np.convolve(env, np.ones(9600) / 9600, "same")
    mix = outm * .6 * (1 - .5 * env) + outv; mix = np.tanh(mix * 1.1); mix *= .95 / np.abs(mix).max(); sf.write(f"{D}/mix_{cut}.wav", mix, SR)
    use_clipper(); import clipper
    words = json.load(open(f"{D}/words.json")); W2 = []
    for w in words:
        for a, b, o in segs:
            if a <= w["s"] < b: W2.append({"w": w["w"], "s": w["s"] - a + o, "e": min(w["e"], b) - a + o})
    style = sys.argv[3] if len(sys.argv) > 3 else "yellow"
    if style == "clean": clean_ass(W2, TC, f"{D}/cap_{cut}.ass")
    else: clipper.write_ass(W2, {"start": 0, "end": TC}, f"{D}/cap_{cut}.ass", "")
    ass = "\n".join(l for l in open(f"{D}/cap_{cut}.ass").read().split("\n") if ",Hook," not in l) + "\n"; open(f"{D}/cap_{cut}.ass", "w").write(ass)
    out = out_path(f"EP010_anesthesia_{style}.mp4")
    # cwd=D so the ass filter gets a bare filename (a "C:" drive colon breaks ffmpeg filter parsing)
    sh(f"ffmpeg -v error -y -i video_{cut}.mp4 -i mix_{cut}.wav -vf \"ass=cap_{cut}.ass\" -c:v libx264 -preset medium -crf 20 -maxrate 9M -bufsize 18M -pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5 -c:a aac -b:a 192k -shortest -movflags +faststart {out}", cwd=D)
    print("FINAL", cut, round(TC, 2), out)
