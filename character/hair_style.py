# Restyle Sim's hair/face from a reference: voluminous swept-back quiff (ash-brown roots -> honey-blond tips),
# shorter tapered sides, straight darker brows, light grey-green eyes, subtle confident smile. All stylized/cartoon.
import bpy, bmesh, sys, math, random
import numpy as np
from mathutils import Vector

OUT_BLEND, OUT_PNG = sys.argv[sys.argv.index("--") + 1:][:2]
sc = bpy.context.scene; rig = bpy.data.objects["RIG-Snow"]
random.seed(4)
dg = bpy.context.evaluated_depsgraph_get()
head = bpy.data.objects["GEO-snow_head"]; hb = bpy.data.objects["GEO-snow_hair_base"]
hbe = hb.evaluated_get(dg); HB = np.array([hbe.matrix_world @ v.co for v in hbe.to_mesh().vertices]); hbe.to_mesh_clear()
eyes = bpy.data.objects["GEO-snow_eyes"]; EZ = sum((eyes.matrix_world @ Vector(c)).z for c in eyes.bound_box) / 8
he0 = head.evaluated_get(dg); HV = np.array([he0.matrix_world @ v.co for v in he0.to_mesh().vertices]); he0.to_mesh_clear()
up = HV[HV[:, 2] > EZ]
C = Vector(((up[:, 0].min() + up[:, 0].max()) / 2, (up[:, 1].min() + up[:, 1].max()) / 2, EZ + .015))
TOPZ = HV[:, 2].max()
print("HL", [round(hairline(p),2) for p in (0, .5, 1.0, 1.5, 2.5)]) if False else None
print("EZ", round(EZ, 3), "TOP", round(TOPZ, 3), "C", tuple(round(x, 3) for x in C))
he = head.evaluated_get(dg)
def above(p, tol=.003):
    d = (p - C).normalized(); return p.z >= zline(math.atan2(d.x, -d.y)) - tol
# fit a smooth skull (ellipsoid) to the head surface above the eyes; the stock mesh is open where the old hair sat
# skull measured from the head: sides +-0.125 above the ears, face front y=-0.15, back of skull y~+0.13, crown ~1.80
ec = np.array([0.0, -0.012, EZ + .015]); rad = np.array([.124, .146, 1.80 - (EZ + .015)])
EC = Vector(ec); C = EC.copy()
print("SKULL", tuple(round(x, 3) for x in ec), tuple(round(x, 3) for x in rad))
def snap(p, n):
    ok, loc, nrm, _ = he.closest_point_on_mesh(p)
    if ok and (loc - p).length < .03 and (loc - EC).length > (p - EC).length - .001:
        return loc + nrm * .003, nrm
    return p, n
def scalp(d):
    d = d.normalized(); u = Vector((d.x / rad[0], d.y / rad[1], d.z / rad[2])); t = 1 / u.length
    p = EC + d * t; n = Vector(((p.x - EC.x) / rad[0] ** 2, (p.y - EC.y) / rad[1] ** 2, (p.z - EC.z) / rad[2] ** 2)).normalized()
    return snap(p, n)
def sph(phi, th):   # phi: 0 = front(-y), + toward +x; th: 0 = top
    return Vector((math.sin(th) * math.sin(phi), -math.sin(th) * math.cos(phi), math.cos(th)))
sm = lambda a, b, x: 0 if x <= a else 1 if x >= b else (lambda t: t * t * (3 - 2 * t))((x - a) / (b - a))
def zline(phi):
    a = abs(phi); return EZ + .085 - .06 * sm(.5, 1.5, a) - .11 * sm(1.7, math.pi, a)
_hl = {}
def hairline(phi):
    k = round(phi, 2)
    if k in _hl: return _hl[k]
    th = .05; last = .05
    while th < 2.8:
        p, n = scalp(sph(phi, th))
        if p is not None and p.z < zline(phi): break
        last = th; th += .02
    _hl[k] = last; return last

# ---------- materials
def hair_mat():
    m = bpy.data.materials.new("sim.hair_v2"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "hcol"
    nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .38; b.inputs["Coat Weight"].default_value = .15; b.inputs["Coat Roughness"].default_value = .3
    b.inputs["Sheen Weight"].default_value = .3; b.inputs["Sheen Tint"].default_value = (1, .9, .7, 1)
    nz = nt.nodes.new("ShaderNodeTexWave"); nz.inputs["Scale"].default_value = 120; nz.inputs["Distortion"].default_value = 3; nz.wave_type = "BANDS"; nz.bands_direction = "X"
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .15
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
HMAT = hair_mat()
ROOT = Vector((.22, .155, .085)); MID = Vector((.58, .45, .26)); TIP = Vector((.90, .78, .52))
def hcol(t, jitter):
    c = ROOT.lerp(MID, min(1, t * 1.6)) if t < .6 else MID.lerp(TIP, (t - .6) / .4)
    return (*(c * (1 + jitter)), 1)

# ---------- lock builder (flattened tapered tube with root->tip color)
bm = bmesh.new(); col = bm.loops.layers.color.new("hcol")
def lock(pts, width, thick, jitter=0.0, up_fn=None):
    rings = []; N = len(pts); SEG = 8
    for i, p in enumerate(pts):
        a = pts[min(i + 1, N - 1)]; b = pts[max(i - 1, 0)]; t = (a - b).normalized()
        out = (p - C).normalized(); side = t.cross(out).normalized(); nrm = side.cross(t).normalized()
        s = i / (N - 1); taper = (.25 + .75 * math.sin(math.pi / 2 * min(1, s / .18))) * (1 - .85 * s ** 3)
        w = width * taper; h = thick * taper
        rings.append(([bm.verts.new(p + side * math.cos(2 * math.pi * j / SEG) * w + nrm * math.sin(2 * math.pi * j / SEG) * h) for j in range(SEG)], s))
    for i in range(N - 1):
        A, sa = rings[i]; B, sb = rings[i + 1]
        for j in range(SEG):
            f = bm.faces.new((A[j], A[(j + 1) % SEG], B[(j + 1) % SEG], B[j]))
            for l in f.loops: l[col] = hcol(sa if l.vert in A else sb, jitter)
    for R_, s in (rings[0], rings[-1]):
        f = bm.faces.new(R_ if s == 0 else R_[::-1])
        for l in f.loops: l[col] = hcol(s, jitter)

# top: swept-back quiff, parting slightly to the character's right
for row in range(3):
    for k in range(10):
        phi0 = -.95 + 1.9 * k / 9 + random.uniform(-.04, .04) + (.1 if row % 2 else 0)
        th0 = hairline(phi0) - row * .06
        pts = []
        for i in range(22):
            s = i / 21
            th = th0 - (th0 + 1.15) * s          # pass over the top to the back
            phi = phi0 * (1 - .1 * s) + .32 * sm(0, .6, s)
            d = sph(phi, abs(th)) if th >= 0 else sph(phi + math.pi, -th)
            base, nrm = scalp(d)
            if base is None or not above(base): continue
            lift = -.004 + .01 * sm(0, .08, s) + (.042 * sm(0, .22, s) * (1 - .75 * sm(.35, 1, s))) * (1 - .45 * abs(phi0)) * (1 - .25 * row) + .005 * row
            dirl = (nrm * (1 - .5 * (1 - s)) + Vector((0, .3, 1)) * .5 * (1 - s)).normalized()
            pts.append(base + dirl * lift)
        if len(pts) > 6: lock(pts, .042 - .004 * row, .016, random.uniform(-.1, .14))
# sides + back: short tapered locks combed down and back
for k in range(28):
    side = 1 if k % 2 else -1; phi0 = side * random.uniform(1.0, 3.0)
    th0 = random.uniform(.9, hairline(phi0) - .05)
    pts = []
    for i in range(8):
        s = i / 7; base, nrm = scalp(sph(phi0 + side * .5 * s, th0 + .25 * s))
        if base is None or not above(base): continue
        pts.append(base + nrm * (.004 + .006 * (1 - s)))
    if len(pts) > 4: lock(pts, .03, .006, random.uniform(-.1, .05))
# scalp cap so nothing bald shows between locks
cap_me = bpy.data.meshes.new("cap"); cb = bmesh.new()
bmesh.ops.create_uvsphere(cb, u_segments=64, v_segments=40, radius=1)
for v in cb.verts:
    p0 = EC + Vector((v.co.x * rad[0], v.co.y * rad[1], v.co.z * rad[2])) * .985
    v.co = snap(p0, Vector((0, 0, 1)))[0]
def in_hair(p):
    d = (p - C).normalized(); return p.z > zline(math.atan2(d.x, -d.y)) + .002
bmesh.ops.delete(cb, geom=[f for f in cb.faces if not in_hair(f.calc_center_median())], context="FACES")
cc = cb.loops.layers.color.new("hcol")
for f in cb.faces:
    for l in f.loops: l[cc] = hcol(.05, 0)
cb.to_mesh(cap_me); cb.free()
cap = bpy.data.objects.new("GEO-sim_hair_cap", cap_me); sc.collection.objects.link(cap)
cap.data.materials.clear(); cap.data.materials.append(HMAT)
for m_ in list(cap.modifiers): cap.modifiers.remove(m_)
me = bpy.data.meshes.new("hair"); bm.to_mesh(me); bm.free()
hair = bpy.data.objects.new("GEO-sim_hair", me); sc.collection.objects.link(hair); hair.data.materials.append(HMAT)
for o in (hair, cap):
    for p in o.data.polygons: p.use_smooth = True
    vg = o.vertex_groups.new(name="DEF-Head"); vg.add(range(len(o.data.vertices)), 1.0, "REPLACE")
    a = o.modifiers.new("Armature", "ARMATURE"); a.object = rig
    o.modifiers.new("Sub", "SUBSURF").render_levels = 2
hb.hide_render = True

# ---------- brows: straighter and darker ash-brown (own material so the hair can stay light)
brows = bpy.data.objects["GEO-snow_eyebrows"]
bm_ = bpy.data.materials["snow.hair"].copy(); bm_.name = "sim.brows"
for n in bm_.node_tree.nodes:
    if n.type == "VALTORGB" and n.name.startswith("Color Ramp"):
        for i_, e in enumerate(n.color_ramp.elements): e.color = ((.10, .07, .04, 1) if i_ == 0 else (.26, .19, .11, 1))
brows.data.materials[0] = bm_
for side in ("L", "R"):
    b = rig.pose.bones.get(f"MSTR-Eyebrow.{side}")
    if b: b.scale = (1.06, 1.0, 1.15)

# ---------- eyes: light grey-green
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "HUE_SAT": n.inputs["Hue"].default_value = .72; n.inputs["Saturation"].default_value = .55; n.inputs["Value"].default_value = 1.15

# ---------- subtle confident half-smile
for side, y in (("L", .011), ("R", .007)):
    rig.pose.bones[f"ACT-Lips_Corner.{side}"].location = (0, y, 0)

# ---------- portrait camera: head & shoulders, 3/4
cam = sc.camera; cam.data.lens = 85
cam.location = (.6, -1.75, 1.6); tgt = Vector((0, 0, 1.56))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.dof.focus_distance = (tgt - cam.location).length
sc.render.resolution_x = 1080; sc.render.resolution_y = 1350
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
sc.render.filepath = OUT_PNG; bpy.ops.render.render(write_still=True)
print("DONE")
