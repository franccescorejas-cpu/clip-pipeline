# Smooth "Gaussian" molecular surface (the look used in pharma animation) from atoms -> mesh JSON per chain.
import json, sys, numpy as np
from skimage.measure import marching_cubes
src, out = sys.argv[1], sys.argv[2]; res = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
d = json.load(open(src)); A = [a for a in d["atoms"] if not a[6]]
R = {"C": 1.7, "N": 1.55, "O": 1.52, "S": 1.8}
meshes = {}
for ch in d["chains"]:
    P = np.array([[a[0], a[1], a[2]] for a in A if a[4] == ch]); Rr = np.array([R.get(a[3], 1.7) for a in A if a[4] == ch])
    if len(P) < 20: continue
    lo = P.min(0) - 6; hi = P.max(0) + 6; dims = np.ceil((hi - lo) / res).astype(int) + 1
    grid = np.zeros(dims, np.float32); g = np.indices((9, 9, 9)).reshape(3, -1).T - 4
    for p, r in zip(P, Rr):
        c = np.round((p - lo) / res).astype(int); idx = c + g; ok = np.all((idx >= 0) & (idx < dims), 1); idx = idx[ok]
        q = lo + idx * res; d2 = np.sum((q - p) ** 2, 1); grid[idx[:, 0], idx[:, 1], idx[:, 2]] += np.exp(-1.8 * d2 / (r * r))
    v, f, n, _ = marching_cubes(grid, level=1.0, spacing=(res, res, res)); v += lo
    meshes[ch] = {"v": np.round(v, 2).flatten().tolist(), "n": np.round(-n, 3).flatten().tolist(), "f": f.flatten().tolist()}
    print(ch, len(P), "atoms ->", len(v), "verts")
json.dump(meshes, open(out, "w"), separators=(",", ":"))
