# EP009 score + sound design: recorded orchestra (VSCO-2 CE). Tension at the injury and pain, a "lock" hit when ibuprofen jams the enzyme,
# warm resolve as the volume goes back down. Writes music.wav into the episode work dir.
import sys, os, json, re, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from studio_config import ep, use_orchestra
use_orchestra(); import orchestra as O
D = ep("ep009"); SR = O.SR; P = json.load(open(f"{D}/plan.json")); L, T = P["lines"], P["T"]; W = json.load(open(f"{D}/words.json"))
st = lambda i: 0 if i == 0 else L[i][0]
def word(w, after=0):
    for x in W:
        if x["s"] >= after and re.sub(r"[^a-z]", "", x["w"].lower()).startswith(w): return x["s"]
S = O.Score(T); rng = np.random.default_rng(9)
def lp(x, a):
    k = (1 - a) * a ** np.arange(int(np.log(1e-4) / np.log(a)) + 1); return np.convolve(x, k)[:len(x)]
def whoosh(d=.7): n = rng.standard_normal(int(d * SR)); return lp(n, .9) * np.sin(np.linspace(0, np.pi, len(n))) ** 3 * 2.2
def riser(d): n = rng.standard_normal(int(d * SR)); n = n - lp(n, .95); return n * np.linspace(0, 1, len(n)) ** 3
# bed: D minor, low strings + horn, pulse of piano
Dm, Bb, F, C = [38, 50, 53, 57], [34, 50, 53, 58], [41, 53, 57, 60], [36, 52, 55, 60]
prog = [Dm, Dm, Bb, F, Dm, Bb, C, F]; bar = 2.2
for k, at in enumerate(np.arange(0, st(5), bar)):
    ch = prog[k % len(prog)]; S.play("vc", [ch[0] + 12], at, bar + .3, .55, att=.6, rel=.5); S.play("vla", ch[1:3], at, bar + .3, .32, att=.8, rel=.5)
    for b in range(4): S.play("pno", [ch[0] + 24 if b % 2 == 0 else ch[2] + 12], at + b * bar / 4, .3, .28 + .12 * (k / 8), rel=.3, verb=.3)
S.play("bd", 36, .02, 2.5, .9, rel=1.8, verb=.5)                                                      # hook hit
S.play("trem", [62, 65, 69], st(3), st(5) - st(3), .38, att=.6, rel=.3)                              # sensitisation tension
pn = word("pain", st(4)); S.put(riser(1.4), pn - 1.4, .4, .3); S.play("bd", 36, pn, 2.2, 1.3, rel=1.6, verb=.6); S.play("horn", [26, 33], pn, 1.4, .8, att=.02, rel=.8)
sl, jm = word("slips", st(5)), word("jams", st(5))
S.put(whoosh(1.2), sl - .2, .7, .3)
S.play("bd", 36, jm, 1.8, 1.0, rel=1.2, verb=.5); S.play("glock", [86, 93], jm + .02, .6, .5, rel=1.4, verb=.6); S.play("harp", [62, 69, 74, 81], jm + .05, .6, .4, rel=1.2, verb=.6)
# resolve: warm F major strings from the jam onward, harp shimmer at "difference", calm ending
S.play("vc", [41, 48], jm, T - jm, .6, att=1.2, rel=1.2); S.play("vla", [57, 60], jm + .4, T - jm - .4, .4, att=1.4, rel=1.2); S.play("vln", [65, 69, 72], st(6) + .5, T - st(6) - .5, .32, att=1.8, rel=1.5)
df = word("difference", st(6))
for k in range(8): S.play("harp", [65 + [0, 4, 7, 12, 16, 19, 24, 28][k]], df + k * .07, .6, .35, rel=1, verb=.6)
S.play("pno", [53, 60, 65], word("down", st(8)), 1.5, .45, rel=1.8, verb=.5)
for b in range(1, 9): S.put(whoosh(.5), st(b) - .25, .35, .2)                                       # soft scene-change air
out = S.render(2.4); out = np.tanh(out * 1.3); out *= .9 / np.abs(out).max(); sf.write(f"{D}/music.wav", out, SR); print("music", round(T, 2))
