# EP008 score: playful piano + harp motif (F major) over strings; tension tremolo for the "late prediction"; light button ending.
import os, sys, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from studio_config import ep, use_orchestra
use_orchestra(); import orchestra as O
D = ep("ep008"); SR = O.SR; P = json.load(open(f"{D}/plan.json")); L, T = P["lines"], P["T"]; st = lambda i: 0 if i == 0 else L[i][0]
S = O.Score(T); BPM = 104; B = 60 / BPM
F3, A3, C4, F4, A4, C5 = 53, 57, 60, 65, 69, 72
PROG = [[53, 57, 60], [50, 53, 57], [46, 50, 53], [48, 52, 55]]   # F  Dm  Bb  C
MOT = [72, 69, 72, 74, 72, 69, 65, 67]
bar = 0; t0 = .05
while t0 < st(6) - .1:
    ch = PROG[bar % 4]; S.play("vc", [ch[0] - 12], t0, 4 * B, .55, att=.3, rel=.4); S.play("vla", ch[1:], t0, 4 * B, .35, att=.5, rel=.4)
    for k in range(8):
        at = t0 + k * B / 2
        if at > st(6) - .1: break
        if k % 2 == 0: S.play("pno", [ch[0], ch[2] + 12][k // 2 % 2], at, .25, .55, rel=.2, verb=.25)
        S.play("harp" if bar % 2 else "pno", MOT[k] + (0 if bar % 2 == 0 else -5), at + B / 4, .2, .45 if bar >= 1 else .3, rel=.25, verb=.3)
    if bar >= 2: S.play("glock", [84], t0, .6, .25, rel=.8, verb=.5)
    t0 += 4 * B; bar += 1
# hit when the tickle lands at full strength
S.play("bd", 36, st(4) + 1.2, 1.5, .9, rel=1.2, verb=.5); S.play("horn", [41], st(4) + 1.2, 1.2, .7, att=.05, rel=.6)
# "late" prediction: tremolo tension, then resolve
S.play("trem", [65, 68, 72], st(6), nd := (st(7) - st(6)), .55, att=.2, rel=.3); S.play("vc", [41], st(6), st(7) - st(6), .7, att=.2, rel=.3)
# ending: two playful notes + harp gliss
S.play("pno", [65, 77], st(7) + .2, .3, .6, rel=.4); S.play("pno", [72, 84], st(7) + .55, .5, .6, rel=.8)
for k in range(10): S.play("harp", [65 + [0, 2, 4, 5, 7, 9, 11, 12, 14, 16][k]], st(7) + .9 + k * .05, .5, .35, rel=.8, verb=.6)
out = S.render(2.2); out = np.tanh(out * 1.3); out *= .9 / np.abs(out).max(); sf.write(f"{D}/music.wav", out, SR); print("music", round(T, 2))
