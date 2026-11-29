# mmCIF (RCSB) -> compact JSON for the engine: heavy atoms with element, chain, residue name; centered.
import gzip, json, sys
src, out = sys.argv[1], sys.argv[2]; keep_het = set((sys.argv[3] if len(sys.argv) > 3 else "").split(",")) - {""}
cols, atoms = [], []
for line in gzip.open(src, "rt"):
    if line.startswith("_atom_site."): cols.append(line.split(".")[1].strip()); continue
    if line.startswith(("ATOM", "HETATM")) and cols:
        f = line.split(); r = dict(zip(cols, f))
        if r.get("pdbx_PDB_model_num", "1") != "1" or r["type_symbol"] == "H": continue
        het = line.startswith("HETATM")
        if het and r["label_comp_id"] not in keep_het: continue
        atoms.append([round(float(r["Cartn_x"]), 2), round(float(r["Cartn_y"]), 2), round(float(r["Cartn_z"]), 2), r["type_symbol"], r["auth_asym_id"], r["label_comp_id"], 1 if het else 0])
cx = sum(a[0] for a in atoms) / len(atoms); cy = sum(a[1] for a in atoms) / len(atoms); cz = sum(a[2] for a in atoms) / len(atoms)
for a in atoms: a[0] = round(a[0] - cx, 2); a[1] = round(a[1] - cy, 2); a[2] = round(a[2] - cz, 2)
json.dump({"atoms": atoms, "chains": sorted({a[4] for a in atoms})}, open(out, "w"), separators=(",", ":"))
print(out, len(atoms), "atoms, chains", sorted({a[4] for a in atoms}), "het", sorted({a[5] for a in atoms if a[6]}))
