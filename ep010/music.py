# EP010 score + sound design: recorded orchestra (VSCO-2 CE). Hushed, clinical, a little eerie.
# Hook hit as the brain goes dark, soft sleep lullaby, alarm-ish ring at "noise", cold low drone under the surgery,
# a "click" hit when propofol wedges in, strings falling as neurons go quiet, near-silence in the gap, low swell at "coma".
import sys, os, json, re, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from studio_config import ep, use_orchestra
use_orchestra(); import orchestra as O
D = ep("ep010"); SR = O.SR; P = json.load(open(f"{D}/plan.json")); L, T = P["lines"], P["T"]; W = json.load(open(f"{D}/words.json"))
st = lambda i: 0 if i == 0 else L[i][0]
def word(w, after=0):
    for x in W:
        if x["s"] >= after and re.sub(r"[^a-z]", "", x["w"].lower()).startswith(w): return x["s"]
S = O.Score(T); rng = np.random.default_rng(10)
def lp(x, a):
    k = (1 - a) * a ** np.arange(int(np.log(1e-4) / np.log(a)) + 1); return np.convolve(x, k)[:len(x)]
def whoosh(d=.7): n = rng.standard_normal(int(d * SR)); return lp(n, .9) * np.sin(np.linspace(0, np.pi, len(n))) ** 3 * 2.2
def riser(d): n = rng.standard_normal(int(d * SR)); n = n - lp(n, .95); return n * np.linspace(0, 1, len(n)) ** 3
def heartbeat(at, n, gap=.9, g=.5):
    for k in range(n): S.play("bd", 36, at + k * gap, .5, g, rel=.4, verb=.2); S.play("bd", 36, at + k * gap + .22, .4, g * .6, rel=.3, verb=.2)
# hook: low hit, cello drone, piano pings fading with the dark wave
S.play("bd", 36, .02, 2.5, .9, rel=1.8, verb=.5); S.play("vc", [38, 45], 0, st(1) + .3, .5, att=.4, rel=.6)
nt = word("doesn"); S.put(whoosh(1.6), nt - .2, .5, .4)
for k, m in enumerate([74, 69, 65, 62]): S.play("pno", [m], .4 + k * .45, .6, .35 * (1 - k * .18), rel=.8, verb=.5)
# sleep: soft lullaby (harp + vla), then a bright ring at "noise" and a lift at "wake"
for k, at in enumerate(np.arange(st(1), st(2) - .2, .5)): S.play("harp", [[62, 69, 74, 69][k % 4]], at, .5, .3, rel=1, verb=.6)
S.play("vla", [57, 62], st(1), st(2) - st(1), .3, att=.8, rel=.6)
ns, wk = word("noise", st(1)), word("wake", st(1))
S.play("glock", [88, 95], ns, .4, .55, rel=1, verb=.5); S.play("glock", [88, 95], ns + .25, .4, .4, rel=1, verb=.5); S.play("vln", [74, 78, 81], wk, .9, .4, att=.05, rel=.6)
# surgery: cold drone (trem high + low vc), heartbeat; nothing reacts
S.play("trem", [76, 77], st(2), st(3) - st(2), .22, att=.6, rel=.4); S.play("vc", [38], st(2), st(3) - st(2) + .4, .55, att=.5, rel=.6)
heartbeat(st(2) + .2, 4, .85, .35); ct = word("cut", st(2)); S.put(whoosh(.5), ct - .1, .5, .2)
# molecular section: D minor pulse, piano 8ths, builds to the propofol click
Dm, Bb, Gm, A = [38, 50, 53, 57], [34, 50, 53, 58], [43, 50, 55, 58], [45, 49, 52, 57]
prog = [Dm, Bb, Gm, A]; bar = 2.0
for k, at in enumerate(np.arange(st(3), st(5), bar)):
    ch = prog[k % 4]; S.play("vc", [ch[0] + 12], at, bar + .3, .5, att=.5, rel=.5); S.play("vla", ch[1:3], at, bar + .3, .3, att=.7, rel=.5)
    for b in range(4): S.play("pno", [ch[2] + 12 if b % 2 else ch[0] + 24], at + b * bar / 4, .3, .25 + .05 * k, rel=.3, verb=.3)
cm = word("calm", st(4)); S.play("harp", [62, 65, 69, 74], cm, .6, .35, rel=1.2, verb=.6)
we = word("wedges", st(5)); S.put(riser(1.0), we - 1.0, .35, .3); S.play("bd", 36, we + .2, 1.8, 1.1, rel=1.2, verb=.5); S.play("glock", [81, 88], we + .22, .6, .45, rel=1.4, verb=.6)
cl = word("chloride", st(5)); S.play("trem", [62, 65, 69], cl, st(6) - cl, .3, att=.3, rel=.5)
qt = word("quiet", st(5))
for k, m in enumerate([69, 65, 62, 57, 53]): S.play("vln", [m], qt - .2 + k * .28, .5, .35 * (1 - k * .12), att=.05, rel=.5, verb=.5)   # falling line: neurons go quiet
# network: low strings thinning out as links drop
S.play("vc", [38, 45], st(6), st(7) - st(6), .5, att=.4, rel=.8); S.play("vla", [57, 62], st(6), (st(7) - st(6)) * .6, .28, att=.4, rel=1.2)
tk = word("talking", st(6)); S.put(whoosh(1.4), tk - .2, .5, .5)
# gap: near silence, one long high harmonic
S.play("vln", [86], st(7) + .3, st(8) - st(7), .12, att=1, rel=1); gp = word("gap", st(7)); S.play("pno", [38, 45], gp, 1.2, .35, rel=1.5, verb=.6)
# end: low swell at "coma", single piano note on "sleep" that rings into the loop
cma = word("coma", st(8)); S.play("horn", [26, 33], cma - .3, 1.8, .55, att=.3, rel=1); S.play("vc", [38, 45], cma - .3, T - cma + .3, .5, att=.5, rel=1.2)
S.play("pno", [62, 69, 74], word("sleep", cma), 1.5, .4, rel=1.8, verb=.5)
for b in range(1, 9): S.put(whoosh(.5), st(b) - .25, .3, .2)                                        # soft scene-change air
out = S.render(2.6); out = np.tanh(out * 1.3); out *= .9 / np.abs(out).max(); sf.write(f"{D}/music.wav", out, SR); print("music", round(T, 2))
