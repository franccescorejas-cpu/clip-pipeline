# EP012 "What if you never slept again?" score: recorded orchestra (VSCO-2 CE). usage: python music.py <work dir> -> music.wav
# Calm lullaby that slowly goes wrong: microsleep drops, rising tremolo for the hallucinations, warm harp for the brain wash,
# ticking clock for the 11 days, a warm resolve at the recovery, one low hit on "wait".
import sys, os, json, re, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from studio_config import use_orchestra
use_orchestra(); import orchestra as O
D = sys.argv[1]; SR = O.SR; P = json.load(open(f"{D}/plan.json")); L, T = P["lines"], P["T"]; W = json.load(open(f"{D}/words.json"))
st = lambda i: 0 if i == 0 else L[i][0]; nd = lambda i: T if i >= 9 else L[i + 1][0]
def word(w, after=0):
    for x in W:
        if x["s"] >= after and re.sub(r"[^a-z]", "", x["w"].lower()).startswith(w): return x["s"]
    return after + .5
S = O.Score(T); rng = np.random.default_rng(12)
def lp(x, a):
    k = (1 - a) * a ** np.arange(int(np.log(1e-4) / np.log(a)) + 1); return np.convolve(x, k)[:len(x)]
def whoosh(d=.9): n = rng.standard_normal(int(d * SR)); return lp(n, .9) * np.sin(np.linspace(0, np.pi, len(n))) ** 3 * 2.2
def riser(d): n = rng.standard_normal(int(d * SR)); n = n - lp(n, .95); return n * np.linspace(0, 1, len(n)) ** 3
# hook: low hit + cello drone on D, a lullaby figure on piano that is slightly off
S.play("bd", 36, .02, 2.2, .9, rel=1.6, verb=.5); S.play("vc", [38, 45], 0, st(2) - 0, .5, att=.6, rel=.8)
for k, m in enumerate([69, 65, 62, 65]): S.play("pno", [m], .35 + k * .5, .7, .33, rel=.9, verb=.5)
nv = word("never"); S.put(whoosh(1.0), nv - .1, .4, .3)
# day 1: calm piano lullaby on D minor, harp, slow strings
prog = [[38, 50, 53, 57], [34, 50, 53, 58], [41, 53, 57, 60], [36, 52, 55, 60]]; bar = 2.2
for k, at in enumerate(np.arange(st(1), st(2), bar)):
    ch = prog[k % 4]; S.play("vla", ch[1:3], at, bar + .2, .28, att=.7, rel=.5)
    for b in range(4): S.play("pno", [[ch[2] + 12, ch[0] + 24, ch[1] + 12, ch[2] + 24][b]], at + b * bar / 4, .4, .3, rel=.5, verb=.4)
# day 2 microsleeps: music dips to a single low note, a drop (bd) at each blackout
sec = word("seconds", st(2))
for off in (sec - .1, sec + 1.05):
    S.play("bd", 36, off, 1.4, .95, rel=1.2, verb=.5); S.put(whoosh(.6), off - .3, .4, .3)
S.play("vc", [38], st(2), nd(2) - st(2), .45, att=.4, rel=.8); S.play("trem", [74, 77], st(2), nd(2) - st(2), .16, att=1.2, rel=.5)
# day 3 hallucinations: tremolo rises, dissonant violin cluster at "shadows", glock sparkle at "faces"
th, sh, fc = word("things", st(3)), word("shadows", st(3)), word("faces", st(3))
S.play("trem", [62, 65, 69], st(3), nd(3) - st(3), .4, att=.8, rel=.4); S.play("vc", [37], st(3), nd(3) - st(3), .5, att=.4, rel=.7)
S.put(riser(1.4), sh - 1.4, .4, .3); S.play("vln", [76, 77, 82], sh, 1.6, .38, att=.1, rel=.8); S.play("horn", [25], sh, 1.4, .6, att=.1, rel=.7)
S.play("glock", [88, 93, 91], fc, .5, .45, rel=1.2, verb=.6); S.play("bd", 36, fc, 1.8, 1.0, rel=1.3, verb=.5)
# wash: warm harp arpeggios in F, cello, strings bloom at "flushes"
wa, fl = word("washes", st(4)), word("flushes", st(4)); S.put(whoosh(1.4), wa - .3, .6, .4)
for k in range(int(max(1, (nd(4) - wa) / .22))): S.play("harp", [[65, 69, 72, 77, 81, 77, 72, 69][k % 8]], wa + k * .22, .5, .3, rel=1, verb=.6)
S.play("vc", [41, 48], wa, nd(4) - wa, .55, att=.8, rel=1.0); S.play("vln", [72, 76, 81], fl, nd(4) - fl, .3, att=1.0, rel=1.0)
# misfire: tension returns: heartbeat that speeds up, low horn, trem
sy = word("stays", st(5)); mis = word("misfiring", st(5)); S.play("trem", [62, 65, 68], sy, nd(5) - sy, .38, att=.4, rel=.4); S.play("vc", [38], sy, nd(5) - sy, .5, att=.3, rel=.6)
b = sy; g = .35
while b < nd(5) - .2: S.play("bd", 36, b, .5, g, rel=.4, verb=.2); S.play("bd", 36, b + .2, .4, g * .6, rel=.3, verb=.2); b += max(.38, .85 - .3 * (b - sy)); g = min(.9, g + .06)
S.play("horn", [26, 33], mis, 1.2, .7, att=.1, rel=.7); S.put(riser(1.2), mis - 1.2, .35, .3)
# timeline: 11 ticks (one per day) over a rising cello, a bell at the end
t0, t1 = word("eleven", st(6)) - .6, st(7) - .2; tick = O.note("pno", 96, .1, 1., rel=.1)
for d in range(11): S.put(tick, t0 + (t1 - t0) * d / 11, .5, .1)
S.play("vc", [38, 45, 50], st(6), nd(6) - st(6), .5, att=1.4, rel=.6); S.play("vln", [74, 77], word("teenager", st(6)), nd(6) - st(6) - 1, .25, att=1.8, rel=.6)
# fray: sparse, dissonant: detuned violin pair, falling notes, silence
for k, m in enumerate([81, 80, 77, 76, 72, 69]): S.play("vln", [m], st(7) + .4 + k * .5, .6, .3 * (1 - k * .1), att=.05, rel=.6, verb=.5)
S.play("trem", [61, 62], st(7), nd(7) - st(7), .2, att=.6, rel=.4); S.play("vc", [37], st(7), nd(7) - st(7), .4, att=.4, rel=.6)
# recover: black, then warm major swell on "recovered"
rc = word("recovered", st(8)); sl = word("slept", st(8))
S.play("vc", [41], sl, rc - sl + 1, .35, att=.8, rel=.8); S.play("vc", [41, 48], rc - .5, nd(8) - rc + .5, .55, att=.6, rel=1.0); S.play("vla", [57, 60], rc - .3, nd(8) - rc + .3, .35, att=.7, rel=1.0); S.play("vln", [65, 69, 72], rc, nd(8) - rc, .35, att=.8, rel=1.0)
for k in range(8): S.play("harp", [65 + [0, 4, 7, 12, 16, 19, 24, 28][k]], rc + k * .07, .6, .35, rel=1, verb=.6)
# end: lullaby again, then a single low hit on "wait" that rings into the loop
cl, wt = word("cleaning", st(9)), word("wait", st(9))
for k, m in enumerate([69, 65, 62, 65, 69, 65]): S.play("pno", [m], st(9) + k * .55, .7, .3, rel=.9, verb=.5)
S.play("vc", [38, 45], st(9), T - st(9), .5, att=.5, rel=1.2); S.play("harp", [62, 69, 74, 81], cl, .6, .3, rel=1.2, verb=.6)
S.play("bd", 36, wt, 3., 1.2, rel=2., verb=.6); S.play("horn", [26, 33], wt, 2., .55, att=.2, rel=1.)
for b in range(1, 10): S.put(whoosh(.5), st(b) - .25, .3, .2)
out = S.render(2.6); out = np.tanh(out * 1.3); out *= .9 / np.abs(out).max(); sf.write(f"{D}/music.wav", out, SR); print("music", round(T, 2))
