# EP007 "What if the Sun vanished": pick best voice takes -> plan -> render 3D segments -> score -> captions -> full + short cut.
import sys, json, subprocess, os, re, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from studio_config import ep, out_path, sh, render, use_clipper
D = ep("ep007"); SR = 48000; FPS = 30; step = sys.argv[1]
LINES = json.load(open(f"{HERE}/lines.json", encoding="utf-8"))
def load(p):
    a, sr = sf.read(p); a = a if a.ndim == 1 else a.mean(1); a = np.interp(np.arange(int(len(a) * SR / sr)) * (sr / SR), np.arange(len(a)), a)
    nz = np.where(np.abs(a) > .015)[0]; return a[max(nz[0] - 480, 0):nz[-1] + 1200]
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
            a = load(p); a16 = np.interp(np.arange(int(len(a) * 16000 / SR)) * (SR / 16000), np.arange(len(a)), a).astype(np.float32)
            heard = " ".join(w["w"] for w in clipper.transcribe(a16)); hw = [NUM.get(w, w) for w in norm(heard)]
            score = difflib.SequenceMatcher(None, norm(txt), hw).ratio(); print(i, sd, round(score, 3), round(len(a) / SR, 2), heard)
            if best is None or score > best[0] + .02: best = (score, sd)
        pick[i] = best[1]
    json.dump(pick, open(f"{D}/pick.json", "w")); print(pick)
if step == "plan":
    pick = json.load(open(f"{D}/pick.json"))
    GAP = [.55, .4, .45, .5, .5, .45, .55, .45, .4, .55, .5, .35, .7, 0]
    t = .3; lines = []; v = []
    for i in range(14):
        a = load(f"{D}/vo/l{i:02d}_s{pick[str(i)]}.wav"); lines.append([round(t, 3), round(t + len(a) / SR, 3)]); v.append((t, a)); t += len(a) / SR + GAP[i]
    T = t + 1.2; vo = np.zeros(int(T * SR))
    for s, a in v: vo[int(s * SR):int(s * SR) + len(a)] += a / np.abs(a).max()
    sf.write(f"{D}/vo.wav", vo * .9, SR); json.dump({"lines": lines, "T": T}, open(f"{D}/plan.json", "w")); print(lines, T)
P = json.load(open(f"{D}/plan.json")) if os.path.exists(f"{D}/plan.json") else None
if P:
    L, T = P["lines"], P["T"]; st = lambda i: 0 if i == 0 else L[i][0]
    NAMES = [(0, "hook"), (1, "earth1"), (2, "light"), (3, "gravity"), (4, "dark"), (5, "jupiter"), (6, "orbit"), (7, "plants"), (8, "freeze1"), (9, "freeze2"), (10, "section"), (11, "vent"), (13, "end")]
    SHOTS = [(st(i), (T if k == len(NAMES) - 1 else st(NAMES[k + 1][0])), n, i) for k, (i, n) in enumerate(NAMES)]
    CV = .9; CE = st(4) + (st(5) - st(4)) * .22
if step == "render":
    os.makedirs(f"{D}/seg", exist_ok=True); only = sys.argv[2:]
    for k, (a, b, n, li) in enumerate(SHOTS):
        if only and str(k) not in only: continue
        d = round(b - a, 3); render(f"sims/ep007.html?seg={n}&dur={d}&g0={a:.3f}&cv={CV}&ce={CE:.3f}", f"{D}/seg/{k:02d}.mp4", FPS); print("seg", k, n, d, flush=True)
if step == "final":
    cut = sys.argv[2] if len(sys.argv) > 2 else "full"
    DROP = {"full": [], "short": ["jupiter", "plants"]}[cut]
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
    clipper.write_ass(W2, {"start": 0, "end": TC}, f"{D}/cap_{cut}.ass", "")
    ass = "\n".join(l for l in open(f"{D}/cap_{cut}.ass").read().split("\n") if ",Hook," not in l) + "\n"; open(f"{D}/cap_{cut}.ass", "w").write(ass)
    out = out_path(f"EP007_sun_vanished_{cut}.mp4")
    # cwd=D so the ass filter gets a bare filename (a "C:" drive colon breaks ffmpeg filter parsing)
    sh(f"ffmpeg -v error -y -i video_{cut}.mp4 -i mix_{cut}.wav -vf \"ass=cap_{cut}.ass\" -c:v libx264 -preset medium -crf 20 -maxrate 9M -bufsize 18M -pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5 -c:a aac -b:a 192k -shortest -movflags +faststart {out}", cwd=D)
    print("FINAL", cut, round(TC, 2), out)
