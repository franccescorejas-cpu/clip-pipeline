"""Episode pipeline, driven by epNNN/episode.json. Every step is resumable: it is skipped when its output exists (use --force).

  python pipeline.py ep011                 # all steps
  python pipeline.py ep011 render final    # only these steps
  python pipeline.py ep011 render --force  # redo a step

Steps: voice pick plan words sound render final qc sheet
episode.json keys:
  out         output file stem, e.g. "EP011_night_shift_2"
  mode        "segments": one Three.js page per shot (?seg=NAME&dur=&cues=), like EP009/EP010
              "page":     one page renders the whole timeline (reads sims/<ep>.plan.json + .words.json), like EP006
  shots       segments mode: [[first_line, "scene"], ...]
  cuewords    segments mode: {"scene": {"cue": "wordprefix"}}; page mode gets every word's time instead
  gap         pause after each line (s); "tail" extra seconds after the last line
  seeds       Chatterbox seeds to try per line (best transcript match wins); "cfg" cfg_weight
  inserts     {"line_index": "file.wav"}: extra pre-recorded VO placed after that line (e.g. a radio voice)
  captions    ["yellow"] or ["yellow", "clean"]; "caption_until" = first line index with no captions (e.g. a choice screen)
  sound       script in the episode folder that writes music.wav (default music.py)
Env: MB=4 motion blur (segments mode), STUDIO_DEVICE=cpu for voice without a GPU.
"""
import sys, os, json, re, subprocess, shutil, urllib.parse, difflib, glob
import numpy as np, soundfile as sf
REPO = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, REPO)
from studio_config import ep, out_path, sh, render, use_clipper, SIM_STUDIO, DEVICE

SR, FPS = 48000, 30
NUM = {"1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "8": "eight", "20": "twenty", "30": "thirty"}
norm = lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower().replace("min-its", "minutes").replace("minnit", "minute").replace("min-it", "minute")).split()


def load(p):
    a, sr = sf.read(p); a = a if a.ndim == 1 else a.mean(1); a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
    nz = np.where(np.abs(a) > .015)[0]; return a[max(nz[0] - 5760, 0):nz[-1] + 1200]   # 5760 pre-roll: do not shrink (clips soft first words)


def to16(a): return np.interp(np.arange(int(len(a) * 16000 / SR)) * SR / 16000, np.arange(len(a)), a).astype(np.float32)


class Episode:
    def __init__(self, name):
        self.name = name; self.src = os.path.join(REPO, name); self.D = ep(name)
        self.cfg = json.load(open(f"{self.src}/episode.json", encoding="utf-8"))
        self.lines = json.load(open(f"{self.src}/lines.json", encoding="utf-8"))
        # prepared assets shipped in the repo (so a machine without the voice model can still render)
        for f in ("vo.wav", "music.wav", "words.json", "plan.json", "pick.json"):
            s = f"{self.src}/work/{f}"
            if os.path.exists(s) and not os.path.exists(f"{self.D}/{f}"): shutil.copy(s, self.D)

    def has(self, *fs): return all(os.path.exists(f"{self.D}/{f}") for f in fs)
    def plan(self): return json.load(open(f"{self.D}/plan.json"))
    def words(self): return json.load(open(f"{self.D}/words.json"))
    def outs(self): return [out_path(f"{self.cfg['out']}_{c}.mp4") for c in self.cfg.get("captions", ["yellow"])]

    # ---------------- voice: Chatterbox takes for every line and seed ----------------
    def step_voice(self, force):
        os.makedirs(f"{self.D}/vo", exist_ok=True); seeds = self.cfg.get("seeds", [7, 11])
        todo = [(i, sd) for sd in seeds for i in range(len(self.lines)) if force or not os.path.exists(f"{self.D}/vo/l{i:02d}_s{sd}.wav")]
        if not todo: return "skip"
        import torch, torchaudio as ta
        from chatterbox.tts import ChatterboxTTS
        m = ChatterboxTTS.from_pretrained(device=DEVICE)
        for i, sd in todo:
            txt, ex = self.lines[i]; torch.manual_seed(sd); w = m.generate(txt, exaggeration=ex, cfg_weight=self.cfg.get("cfg", .45))
            ta.save(f"{self.D}/vo/l{i:02d}_s{sd}.wav", w, m.sr); print("  voice", i, sd, flush=True)
        del m

    # ---------------- pick: best take per line by transcript match ----------------
    def step_pick(self, force):
        if self.has("pick.json") and not force: return "skip"
        use_clipper(); import clipper
        pick = {}
        for i, (txt, _) in enumerate(self.lines):
            best = None
            for sd in self.cfg.get("seeds", [7, 11]):
                p = f"{self.D}/vo/l{i:02d}_s{sd}.wav"
                if not os.path.exists(p): continue
                a = load(p); heard = " ".join(w["w"] for w in clipper.transcribe(to16(a))); hw = [NUM.get(w, w) for w in norm(heard)]
                score = difflib.SequenceMatcher(None, norm(txt), hw).ratio(); print(f"  {i} s{sd} {score:.3f} {len(a) / SR:.2f}s {heard}")
                if best is None or score > best[0] + .02: best = (score, sd)
            if best[0] < .85: print(f"  WARN line {i}: best take only matches {best[0]:.2f}. Listen to it, or reword the line.")
            pick[i] = best[1]
        json.dump(pick, open(f"{self.D}/pick.json", "w")); print(" ", pick)

    # ---------------- plan: stitch the voice, line times ----------------
    def step_plan(self, force):
        if self.has("plan.json", "vo.wav") and not force: return "skip"
        pick = json.load(open(f"{self.D}/pick.json")); gap = self.cfg.get("gap", [.4] * len(self.lines)); ins = self.cfg.get("inserts", {})
        t = .3; lines, parts, extra = [], [], {}
        for i in range(len(self.lines)):
            a = load(f"{self.D}/vo/l{i:02d}_s{pick[str(i)]}.wav"); lines.append([round(t, 3), round(t + len(a) / SR, 3)]); parts.append((t, a, 1.)); t += len(a) / SR + gap[i]
            if str(i) in ins:
                c = load(f"{self.src}/{ins[str(i)]}"); extra[str(i)] = [round(t, 3), round(t + len(c) / SR, 3)]; parts.append((t, c, .8)); t += len(c) / SR + .6
        T = t + self.cfg.get("tail", 1.2); vo = np.zeros(int(T * SR))
        for s, a, g in parts: vo[int(s * SR):int(s * SR) + len(a)] += a / np.abs(a).max() * g
        sf.write(f"{self.D}/vo.wav", vo * .9, SR); json.dump({"lines": lines, "T": T, "inserts": extra}, open(f"{self.D}/plan.json", "w")); print(" ", round(T, 2), "s")

    # ---------------- words: script words timed by Parakeet, aligned to the script text ----------------
    def step_words(self, force):
        if self.has("words.json") and not force: return "skip"
        use_clipper(); import clipper
        P = self.plan(); vo, _ = sf.read(f"{self.D}/vo.wav"); out = []
        for (a, b), (txt, _) in zip(P["lines"], self.lines):
            heard = clipper.transcribe(to16(vo[int(a * SR):int(b * SR)])); sw = txt.split()
            sn = [(norm(w) or [""])[0] for w in sw]; hn = [NUM.get(x, x) for x in ((norm(h["w"]) or [""])[0] for h in heard)]
            tm = [None] * len(sw)
            for blk in difflib.SequenceMatcher(None, sn, hn).get_matching_blocks():
                for k in range(blk.size): h = heard[blk.b + k]; tm[blk.a + k] = (a + h["s"], a + h["e"])
            lo, hi = a + (heard[0]["s"] if heard else 0), a + (heard[-1]["e"] if heard else b - a); i = 0
            while i < len(sw):   # unmatched words: spread between known neighbours by length
                if tm[i]: i += 1; continue
                j = i
                while j < len(sw) and not tm[j]: j += 1
                t0 = tm[i - 1][1] if i else lo; t1 = tm[j][0] if j < len(sw) else hi; Ls = [len(w) + 1 for w in sw[i:j]]; acc = t0
                for k, l in zip(range(i, j), Ls): d = (t1 - t0) * l / sum(Ls); tm[k] = (acc, acc + d); acc += d
                i = j
            out += [{"w": w, "s": round(s0, 3), "e": round(e0, 3)} for w, (s0, e0) in zip(sw, tm)]
        json.dump(out, open(f"{self.D}/words.json", "w")); print(" ", len(out), "words")

    # ---------------- sound: the episode's score / sound design script writes music.wav ----------------
    def step_sound(self, force):
        if self.has("music.wav") and not force: return "skip"
        subprocess.run([sys.executable, f"{self.src}/{self.cfg.get('sound', 'music.py')}", self.D], check=True)

    # ---------------- render ----------------
    def shots(self):
        P = self.plan(); L, T = P["lines"], P["T"]; st = lambda i: 0 if i == 0 else L[i][0]; S = self.cfg["shots"]
        return [(st(i), T if k == len(S) - 1 else st(S[k + 1][0]), n) for k, (i, n) in enumerate(S)]

    def cues_for(self, name, a, b, W):
        out = {}
        for key, w in self.cfg.get("cuewords", {}).get(name, {}).items():
            hit = [x for x in W if a - .05 <= x["s"] < b and re.sub(r"[^a-z]", "", x["w"].lower()).startswith(w)]
            if hit: out[key] = round(hit[0]["s"] - a, 3)
        return out

    def step_render(self, force, only=()):
        from tilecheck import black_tiles
        os.makedirs(f"{self.D}/seg", exist_ok=True); MB = int(os.environ.get("MB", "1")); page = f"sims/{self.name}.html"
        if self.cfg.get("mode", "segments") == "page":
            if self.has("video_raw.mp4") and not force: return "skip"
            P = self.plan(); json.dump(P, open(f"{SIM_STUDIO}/sims/{self.name}.plan.json", "w")); json.dump(self.words(), open(f"{SIM_STUDIO}/sims/{self.name}.words.json", "w"))
            render(page, f"{self.D}/video_raw.mp4", FPS); bad = black_tiles(f"{self.D}/video_raw.mp4", FPS)
            if bad: raise RuntimeError(f"black-tile glitch frames at {bad[:12]} s")
            return
        W = self.words(); did = False
        for k, (a, b, n) in enumerate(self.shots()):
            if only and str(k) not in only: continue
            seg = f"{self.D}/seg/{k:02d}.mp4"
            if os.path.exists(seg) and not force and not only: continue
            d = round(b - a, 3); q = urllib.parse.quote(json.dumps(self.cues_for(n, a, b, W), separators=(",", ":"))); url = f"{page}?seg={n}&dur={d}&cues={q}"
            if MB > 1:
                render(url, f"{self.D}/seg/{k:02d}_raw.mp4", FPS * MB)
                sh(f'ffmpeg -v error -y -i {k:02d}_raw.mp4 -vf "tmix=frames={MB},select=not(mod(n\\,{MB})),setpts=N/{FPS}/TB" -r {FPS} -c:v libx264 -crf 16 -pix_fmt yuv420p {k:02d}.mp4', cwd=f"{self.D}/seg")
            else: render(url, seg, FPS)
            raw = f"{self.D}/seg/{k:02d}_raw.mp4" if MB > 1 else seg; bad = black_tiles(raw, FPS * MB)
            if bad: os.remove(seg); raise RuntimeError(f"seg {k} {n}: black-tile glitch frames at {bad[:12]} s (raw time)")
            print("  seg", k, n, d, "tiles OK", flush=True); did = True
        if not did: return "skip"

    # ---------------- final: concat, mix, captions, loudness ----------------
    def step_final(self, force):
        if all(os.path.exists(o) for o in self.outs()) and not force: return "skip"
        P = self.plan(); T = P["T"]; D = self.D
        if self.cfg.get("mode", "segments") == "page": video = "video_raw.mp4"
        else:
            open(f"{D}/seg/list.txt", "w").write("".join(f"file '{D}/seg/{k:02d}.mp4'\n" for k in range(len(self.cfg["shots"]))))
            sh(f"ffmpeg -v error -y -f concat -safe 0 -i {D}/seg/list.txt -c copy {D}/video.mp4"); video = "video.mp4"
        vo, _ = sf.read(f"{D}/vo.wav"); mu, _ = sf.read(f"{D}/music.wav"); N = int(T * SR)
        vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]; mu = (mu if mu.ndim == 1 else mu.mean(1)); mu = np.pad(mu, (0, max(0, N - len(mu))))[:N]
        env = np.convolve(np.abs(vo), np.ones(4800) / 4800, "same"); env = np.clip(env / (env.max() * .25), 0, 1); env = np.convolve(env, np.ones(9600) / 9600, "same")
        mix = mu * self.cfg.get("music_gain", .6) * (1 - .5 * env) + vo; mix = np.tanh(mix * 1.1); mix *= .95 / np.abs(mix).max(); sf.write(f"{D}/mix.wav", mix, SR)
        use_clipper(); import clipper
        W = self.words(); cu = self.cfg.get("caption_until")
        if cu is not None: W = [w for w in W if w["s"] < P["lines"][cu][0]]
        for style, out in zip(self.cfg.get("captions", ["yellow"]), self.outs()):
            if style == "clean": clean_ass(W, T, f"{D}/cap_{style}.ass")
            else:
                clipper.write_ass(W, {"start": 0, "end": T}, f"{D}/cap_{style}.ass", "")
                a = "\n".join(l for l in open(f"{D}/cap_{style}.ass").read().split("\n") if ",Hook," not in l) + "\n"; open(f"{D}/cap_{style}.ass", "w").write(a)
            # cwd=D so the ass filter gets a bare filename (a "C:" drive colon breaks ffmpeg filter parsing)
            sh(f"ffmpeg -v error -y -i {video} -i mix.wav -vf \"ass=cap_{style}.ass\" -c:v libx264 -preset medium -crf 20 -maxrate 9M -bufsize 18M -pix_fmt yuv420p "
               f"-af loudnorm=I=-14:TP=-1.5 -c:a aac -b:a 192k -shortest -movflags +faststart {out}", cwd=D)
            print("  FINAL", style, round(T, 2), out)

    def step_qc(self, force):
        r = subprocess.run([sys.executable, f"{REPO}/qc.py", self.outs()[0], f"{self.src}/lines.json"], capture_output=True, text=True)
        open(f"{self.D}/qc.txt", "w").write(r.stdout + r.stderr); print(r.stdout.strip())
        if r.returncode: raise RuntimeError("QC failed: " + "; ".join(l for l in r.stdout.split("\n") if l.startswith("FAIL")))

    def step_sheet(self, force):   # 2 fps contact sheet for the morning review (and for Claude to check)
        o = self.outs()[0]; s = o.replace(".mp4", "_sheet.jpg")
        sh(f'ffmpeg -v error -y -i "{o}" -vf "fps=2,scale=180:320,tile=12x8" -frames:v 1 "{s}"'); print("  sheet", s)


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
        ev.append(f"Dialogue: 0,{fmt(s0)},{fmt(e0)},C,,0,0,0,,{{\\fad(60,60)}}" + " ".join(x["w"] for x in ch).rstrip(","))
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")


STEPS = ["voice", "pick", "plan", "words", "sound", "render", "final", "qc", "sheet"]


def run(name, steps=None, force=False, log=print):
    e = Episode(name); done = []
    for s in steps or STEPS:
        log(f"[{name}] {s}"); r = getattr(e, f"step_{s}")(force); done.append((s, r or "ok"))
    return e, done


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; force = "--force" in sys.argv
    if len(a) > 2 and a[1] == "render" and all(x.isdigit() for x in a[2:]): Episode(a[0]).step_render(True, a[2:])   # re-render chosen shots
    else: run(a[0], a[1:] or None, force)
