# EP004 assembly: VO timeline -> shot plan -> render 3D segments + footage -> music/SFX -> captions -> final.
# usage: python3 build.py plan|render|final
import sys, json, subprocess, os, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio_config import ep, sh, render, use_clipper
D = ep("ep004"); SR = 48000; FPS = 30
step = sys.argv[1]

if step == "plan":
    # stitch VO lines with natural gaps; trim silence; slightly speed nothing (keep human pacing)
    GAP = [.35, .45, .3, .35, .25, .4, .25, .4, .35, .45, .5, .5, .55, 0]
    vo = []; lines = []; t = .25
    for i in range(14):
        a, sr = sf.read(f"{D}/vo/l{i:02d}.wav"); a = a if a.ndim == 1 else a.mean(1)
        a = np.interp(np.arange(int(len(a) * SR / sr)) * (sr / SR), np.arange(len(a)), a)
        nz = np.where(np.abs(a) > .015)[0]; a = a[max(nz[0] - 480, 0):nz[-1] + 1200]
        lines.append([round(t, 3), round(t + len(a) / SR, 3)]); vo.append((t, a)); t += len(a) / SR + GAP[i]
    T = t + .6; v = np.zeros(int(T * SR))
    for s, a in vo: v[int(s * SR):int(s * SR) + len(a)] += a
    v = v / np.abs(v).max() * .9; sf.write(f"{D}/vo.wav", v, SR)
    json.dump({"lines": lines, "T": T}, open(f"{D}/plan.json", "w")); print(lines, T)

P = json.load(open(f"{D}/plan.json")); L = P["lines"]; T = P["T"]
st = lambda i: L[i][0]; en = lambda i: L[i][1]
# shot list: (start, end, kind, arg)
mid2 = st(2) + (en(2) - st(2)) * .42; mid9 = st(9) + (en(9) - st(9)) * .5
SHOTS = [(0, st(1), "beetle", 0), (st(1), mid2, "espresso", 0), (mid2, st(3), "3d", "blood"), (st(3), st(4), "3d", "brain"),
         (st(4), st(6), "3d", "adeno"), (st(6), st(7), "3d", "mols"), (st(7), st(8), "3d", "jam"), (st(8), st(9), "3d", "peak"),
         (st(9), mid9, "3d", "half"), (mid9, st(10), "bed", 0), (st(10), st(12), "3d", "flood"), (st(12), st(13), "3d", "grow"), (st(13), T, "beetle", 1)]

if step == "render":
    os.makedirs(f"{D}/seg", exist_ok=True)
    only = sys.argv[2:]
    for k, (a, b, kind, arg) in enumerate(SHOTS):
        d = round(b - a, 3); out = f"{D}/seg/{k:02d}.mp4"
        if only and str(k) not in only: continue
        if kind == "3d":
            extra = f"&cf={(st(11) + .25 - a) / d:.3f}" if arg == "flood" else ""
            render(f"sims/ep004.html?seg={arg}&dur={d}{extra}", out, FPS)
        elif kind == "beetle":
            ss = 0 if arg == 0 else 0
            sp = 5.04 / d if d > 5.04 else 1   # slow-mo stretch if needed
            sh(f'ffmpeg -v error -y -i {D}/clips/kling1.mp4 -vf "setpts=PTS/{min(sp,1):.4f},crop=405:720:380:0,scale=1080:1920:flags=lanczos,unsharp=5:5:.6,fps={FPS}" -t {d} -an -c:v libx264 -crf 16 -pix_fmt yuv420p {out}')
        elif kind == "espresso":   # slow push-in on the still
            n = int(d * FPS) + 1
            sh(f'ffmpeg -v error -y -loop 1 -i {D}/clips/espresso.jpg -vf "scale=-2:3840,crop=2160:3840,zoompan=z=\'1+0.10*on/{n}\':x=\'iw/2-iw/zoom/2\':y=\'ih/2-ih/zoom/2\':d=1:s=1080x1920:fps={FPS},eq=contrast=1.08:saturation=1.1" -frames:v {n} -c:v libx264 -crf 16 -pix_fmt yuv420p {out}')
        elif kind == "bed":        # pan from the 4:40 clock to the man
            n = int(d * FPS) + 1
            sh(f'ffmpeg -v error -y -loop 1 -i {D}/clips/bed.jpg -vf "scale=-2:3840,crop=2160:3840:\'3400-1500*(0.5-0.5*cos(PI*t/{d}))\':0,scale=1080:1920,fps={FPS},eq=saturation=.85" -frames:v {n} -c:v libx264 -crf 16 -pix_fmt yuv420p {out}')
        print("seg", k, kind, arg, d, flush=True)

if step == "final":
    segs = [f"{D}/seg/{k:02d}.mp4" for k in range(len(SHOTS))]
    open(f"{D}/seg/list.txt", "w").write("".join(f"file '{s}'\n" for s in segs))
    sh(f"ffmpeg -v error -y -f concat -safe 0 -i {D}/seg/list.txt -c:v libx264 -crf 16 -r {FPS} -pix_fmt yuv420p {D}/video_raw.mp4")
    # ---- music + sfx
    N = int(T * SR); tt = np.arange(N) / SR; rng = np.random.default_rng(4); m = np.zeros(N)
    def put(sig, at, g=1.):
        s = int(at * SR); e = min(N, s + len(sig))
        if 0 <= s < N: m[s:e] += sig[:e - s] * g
    def lp(x, a):
        k = (1 - a) * a ** np.arange(int(np.log(1e-4) / np.log(a)) + 1)
        return np.convolve(x, k)[:len(x)]
    def boom(f0=45, d=1.5, g=1.):
        t = np.arange(int(d * SR)) / SR; f = f0 + 80 * np.exp(-t / .06); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .45) * g
    def whoosh(d=.8, g=.5):
        n = rng.standard_normal(int(d * SR)); x = np.arange(len(n)) / len(n); return lp(n, .9) * np.sin(np.pi * x) ** 3 * g
    chords = [[110, 130.8, 164.8], [87.3, 110, 130.8], [130.8, 164.8, 196], [98, 123.5, 146.8]]
    pad = np.zeros(N)
    for c in range(int(T / 4) + 1):
        for f in chords[c % 4]:
            s = int(c * 4 * SR); n = min(N - s, int(4.6 * SR))
            if n <= 0: continue
            x = np.arange(n) / SR; w = (np.sin(2 * np.pi * f * x) + .4 * np.sin(2 * np.pi * f * 2.003 * x) + .2 * np.sin(2 * np.pi * f * .5 * x)) * np.minimum(1, x / 1.2) * np.minimum(1, (4.6 - x) / 1.)
            pad[s:s + n] += w * .05
    m += lp(pad, .6)
    pulse_env = np.interp(tt, [0, st(2), st(3), st(8), st(9), st(10), st(11), st(11) + .3, st(12), T], [0, 0, .5, .7, 1, .2, .5, 1, .4, 0])
    bpm_t = 0.
    while bpm_t < T:   # heartbeat-ish sub pulse, faster at the peak
        g = float(np.interp(bpm_t, tt, pulse_env)); put(boom(50, .35, .5) * g, bpm_t); put(boom(55, .3, .35) * g, bpm_t + .22)
        bpm_t += 60 / (70 + 30 * (st(8) <= bpm_t < st(9)))
    for k, (a, b, kind, arg) in enumerate(SHOTS[1:], 1): put(whoosh(.7, .35), a - .35)
    put(boom(38, 3, 1.0), 0.05); put(boom(36, 3, 1.1), st(11) + .25)   # hook hit + crash
    riser = rng.standard_normal(int(2.2 * SR)) * np.linspace(0, 1, int(2.2 * SR)) ** 3; put(lp(riser, .7) * .5, st(11) + .25 - 2.2)
    m *= np.interp(tt, [0, st(13) - .2, st(13), T - .5, T], [1, 1, .35, .35, 0])   # drop out for the closer
    vo, _ = sf.read(f"{D}/vo.wav"); vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
    env = np.convolve(np.abs(vo), np.ones(4800) / 4800, "same"); env = np.clip(env / (env.max() * .25), 0, 1); env = np.convolve(env, np.ones(9600) / 9600, "same")
    mix = m / max(np.abs(m).max(), 1e-6) * .55 * (1 - .55 * env) + vo * 1.0; mix = np.tanh(mix * 1.1); mix *= .95 / np.abs(mix).max()
    sf.write(f"{D}/mix.wav", mix, SR)
    # ---- captions (word timings from VO) + minute chips
    use_clipper(); import clipper
    words = json.load(open(f"{D}/words.json"))
    c = {"start": 0, "end": T}
    clipper.write_ass(words, c, f"{D}/cap.ass", "")
    chips = [(st(2), st(3), "0 MIN"), (st(3), st(4), "10 MIN"), (st(7), st(8), "20 MIN"), (st(8), st(9), "45 MIN"), (st(9), st(10), "5 HOURS")]
    fmt = lambda x: f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
    ass = "\n".join(l for l in open(f"{D}/cap.ass").read().split("\n") if ",Hook," not in l) + "\n"
    ass = ass.replace("[Events]", "[Events]").replace("Style: Cap,", "Style: Chip,Inter Black,58,&H0066D2FF,&H0066D2FF,&H00000000,&HAA000000,1,0,0,0,100,100,2,0,3,14,0,8,60,60,170,1\nStyle: Cap,", 1)
    ass += "".join(f"Dialogue: 1,{fmt(a)},{fmt(b)},Chip,,0,0,0,,{{\\fad(150,150)}}{s}\n" for a, b, s in chips)
    open(f"{D}/cap.ass", "w").write(ass)
    # cwd=D so the ass filter gets a bare filename (a "C:" drive colon breaks ffmpeg filter parsing)
    sh(f"ffmpeg -v error -y -i video_raw.mp4 -i mix.wav -vf \"ass=cap.ass\" -c:v libx264 -preset slow -crf 18 -maxrate 14M -bufsize 28M -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart EP004_caffeine.mp4", cwd=D)
    print("FINAL", T)
