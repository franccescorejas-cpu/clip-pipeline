# Sample-based orchestra (VSCO-2 Community Edition, CC0): load recorded notes, pitch-map, envelope, hall reverb.
import os, re, sys, glob, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); from studio_config import SAMPLES
SR = 48000; ROOT = SAMPLES.as_posix()   # $SAMPLES, else <root>/samples
NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
def midi(name):
    m = re.match(r"([A-G]#?)(-?\d)", name); return 12 * (int(m.group(2)) + 1) + NOTE[m.group(1)]
_cache = {}
def bank(inst):
    if inst in _cache: return _cache[inst]
    b = {}
    for f in sorted(glob.glob(f"{ROOT}/{inst}/*.wav")):
        base = os.path.basename(f)
        if inst == "pno": k = 21 + 2 * int(re.search(r"_(\d{3})\.wav", base).group(1))
        elif inst == "bd": k = 36
        else:
            m = re.search(r"_([A-G]#?\d)[_.]", base) or re.search(r"([A-G]#?\d)", base)
            if not m: continue
            k = midi(m.group(1))
        a, sr = sf.read(f); a = a if a.ndim == 1 else a.mean(1)
        b.setdefault(k, []).append(a.astype(np.float64))
    _cache[inst] = b; return b
def note(inst, m, dur, vel=1.0, att=0.0, rel=0.4, var=0):
    b = bank(inst); k = min(b, key=lambda x: abs(x - m)); a = b[k][var % len(b[k])]
    r = 2 ** ((m - k) / 12)
    n = int((dur + rel) * SR)
    src = np.interp(np.arange(0, len(a) - 1, r), np.arange(len(a)), a)          # pitch-mapped sample
    if len(src) < n:                                                              # sustain loop: overlap-add the body with Hann windows
        h0, h1 = int(len(src) * .3), int(len(src) * .85); body = src[h0:h1]; W = len(body); hop = W // 2; win = np.hanning(W)
        out = np.zeros(n + W); out[:h0] = src[:h0]; out[h0:h0 + W] += body * np.r_[np.ones(hop), win[hop:]]; pos = h0 + hop
        while pos < n: out[pos:pos + W] += body[::1] * win; pos += hop
        src = out[:n]
    s = src[:n]
    e = np.ones(len(s)); nd = int(dur * SR)
    if att > 0: e[:int(att * SR)] = np.linspace(0, 1, min(len(e), int(att * SR)))
    if len(s) > nd: e[nd:] *= np.exp(-np.arange(len(s) - nd) / SR / max(rel / 4, .01))
    return s * e * vel
class Score:
    def __init__(self, T): self.N = int(T * SR); self.dry = np.zeros(self.N); self.wet_send = np.zeros(self.N)
    def put(self, sig, at, g=1., verb=.35):
        s = int(at * SR); e = min(self.N, s + len(sig))
        if 0 <= s < self.N and e > s: self.dry[s:e] += sig[:e - s] * g; self.wet_send[s:e] += sig[:e - s] * g * verb
    def play(self, inst, notes, at, dur, vel=1., att=0., rel=.5, verb=.35):
        for i, m in enumerate(notes if isinstance(notes, (list, tuple)) else [notes]): self.put(note(inst, m, dur, vel, att, rel, var=i), at, 1, verb)
    def render(self, decay=2.6):
        rng = np.random.default_rng(3); n = int(decay * 1.6 * SR); t = np.arange(n) / SR
        ir = rng.standard_normal(n) * np.exp(-t * 6.9 / decay); ir[:int(.02 * SR)] *= np.linspace(0, 1, int(.02 * SR)); ir /= np.sqrt(np.sum(ir ** 2))
        L = 1 << int(np.ceil(np.log2(self.N + n))); wet = np.fft.irfft(np.fft.rfft(self.wet_send, L) * np.fft.rfft(ir, L), L)[:self.N]
        out = self.dry + wet * .9; return out / max(np.abs(out).max(), 1e-9)
