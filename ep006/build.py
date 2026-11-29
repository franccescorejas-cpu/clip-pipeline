# EP006 deep-sea rules horror: plan (VO stitch) -> render page -> sound design -> captions -> final
import os, sys, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio_config import ep, out_path, sh, render, use_clipper, SIM_STUDIO
D = ep("ep006"); SS = SIM_STUDIO.as_posix(); SR = 48000; step = sys.argv[1]
def load(p):
    a, sr = sf.read(p); a = a if a.ndim == 1 else a.mean(1); a = np.interp(np.arange(int(len(a) * SR / sr)) * (sr / SR), np.arange(len(a)), a)
    nz = np.where(np.abs(a) > .015)[0]; return a[max(nz[0] - 480, 0):nz[-1] + 1200]
if step == "plan":
    GAP = [.5, .6, .5, .45, .55, .55, .9, 1.0, 2.6, .35, .7, .8, .9, 0]
    t = .4; lines = []; parts = []; chief = None
    for i in range(14):
        a = load(f"{D}/vo/l{i:02d}.wav"); lines.append([round(t, 3), round(t + len(a) / SR, 3)]); parts.append((t, a, 1.0)); t += len(a) / SR + GAP[i]
        if i == 9:
            c = load(f"{D}/vo/chief.wav"); chief = [round(t, 3), round(t + len(c) / SR, 3)]; parts.append((t, c, .8)); t += len(c) / SR + .7
    T = t + 3.0; v = np.zeros(int(T * SR))
    for s, a, gn in parts: v[int(s * SR):int(s * SR) + len(a)] += a / np.abs(a).max() * gn
    sf.write(f"{D}/vo.wav", v * .9, SR)
    plan = {"lines": lines, "T": T, "chief": chief}; json.dump(plan, open(f"{D}/plan.json", "w")); json.dump(plan, open(f"{SS}/sims/ep006.plan.json", "w")); print(plan)
P = json.load(open(f"{D}/plan.json")); L, T, CH = P["lines"], P["T"], P["chief"]
st = lambda i: 0 if i == 0 else L[i][0]; nd = lambda i: T if i >= 13 else L[i + 1][0]
if step == "render":
    render("sims/ep006.html", f"{D}/video_raw.mp4", 30)
if step == "final":
    N = int(T * SR); tt = np.arange(N) / SR; rng = np.random.default_rng(9); m = np.zeros(N)
    def put(sig, at, g=1.):
        s = int(at * SR); e = min(N, s + len(sig))
        if 0 <= s < N: m[s:e] += sig[:e - s] * g
    def lp(x, a):
        k = (1 - a) * a ** np.arange(int(np.log(1e-4) / np.log(a)) + 1); return np.convolve(x, k)[:len(x)]
    def boom(f0=45, d=1.5, g=1.):
        t = np.arange(int(d * SR)) / SR; f = f0 + 70 * np.exp(-t / .05); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .4) * g
    def ping(f=1150, d=2.5):
        t = np.arange(int(d * SR)) / SR; s = np.sin(2 * np.pi * f * t) * np.exp(-t / .5); return s + .35 * np.pad(s, (int(.45 * SR), 0))[:len(s)]
    def knock():
        t = np.arange(int(.6 * SR)) / SR; return boom(70, .6, 1.) + lp(rng.standard_normal(len(t)), .5) * np.exp(-t / .03) * .6 + np.sin(2 * np.pi * 180 * t) * np.exp(-t / .12) * .5
    def creak(d=1.6):
        t = np.arange(int(d * SR)) / SR; f = 90 + 40 * np.sin(t * 3.1) + 15 * np.sin(t * 17); s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .5; return lp(s, .93) * np.sin(np.pi * t / d) * 1.5
    drone = np.sin(2 * np.pi * 41 * tt) * .5 + np.sin(2 * np.pi * 61.7 * tt) * .25 * (1 + np.sin(tt * .3)) / 2 + lp(rng.standard_normal(N), .985) * 3
    m += drone * np.interp(tt, [0, 1, st(7), st(7) + .6, T - 3, T - 2.6, T], [0, .6, .6, 1, 1, .2, .2])
    for x in np.arange(1.5, st(4), 3.3): put(ping(), x, .25)
    put(creak(), st(4) + (nd(4) - st(4)) * .58, .6)
    put(boom(30, 2.5, 1.2), st(7) + (nd(7) - st(7)) * .45)                       # lights die
    for k in (.4, .58, .76): put(knock(), st(8) + (nd(8) - st(8)) * k, 1.0)      # three knocks
    put(lp(rng.standard_normal(int((CH[1] - CH[0] + .8) * SR)), .3) * .12, CH[0] - .4)   # radio static
    b = st(10)
    while b < T - 3:
        g = .3 + .5 * (b - st(10)) / (T - st(10)); put(boom(55, .35, .5) * g, b); put(boom(60, .3, .35) * g, b + .24); b += .85
    put(boom(32, 3, 1.3), st(12)); put(lp(rng.standard_normal(int(1.2 * SR)), .6) * np.linspace(1, 0, int(1.2 * SR)) * .5, st(12))
    put(boom(28, 3.5, 1.4), st(13) + 1.2)
    vo, _ = sf.read(f"{D}/vo.wav"); vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    env = np.convolve(np.abs(vo), np.ones(4800) / 4800, "same"); env = np.clip(env / (env.max() * .25), 0, 1); env = np.convolve(env, np.ones(9600) / 9600, "same")
    mix = m / np.abs(m).max() * .6 * (1 - .5 * env) + vo; mix = np.tanh(mix * 1.1); mix *= .95 / np.abs(mix).max(); sf.write(f"{D}/mix.wav", mix, SR)
    use_clipper(); import clipper
    words = json.load(open(f"{D}/words.json")); words = [w for w in words if not (st(13) <= w["s"])]   # choice screen has its own text
    clipper.write_ass(words, {"start": 0, "end": T}, f"{D}/cap.ass", "")
    ass = "\n".join(l for l in open(f"{D}/cap.ass").read().split("\n") if ",Hook," not in l) + "\n"; open(f"{D}/cap.ass", "w").write(ass)
    # cwd=D so the ass filter gets a bare filename (a "C:" drive colon breaks ffmpeg filter parsing)
    sh(f"ffmpeg -v error -y -i video_raw.mp4 -i mix.wav -vf \"ass=cap.ass\" -c:v libx264 -preset slow -crf 20 -maxrate 9M -bufsize 18M -pix_fmt yuv420p -af loudnorm=I=-14:TP=-1.5 -c:a aac -b:a 192k -shortest -movflags +faststart {out_path('EP006_deep_sea_rules.mp4')}", cwd=D)
    print("FINAL", T)
