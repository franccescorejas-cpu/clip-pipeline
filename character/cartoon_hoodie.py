# Stylized (cartoon) orange hoodie for Sim, built on the posed body and bound with Surface Deform.
# Smooth soft shell + rolled tubes for collar/cuffs/hem, a bunched hood roll, pouch pocket, drawstrings.
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector, kdtree

OUT_BLEND, OUT_PNG = sys.argv[sys.argv.index("--") + 1:][:2]
sc = bpy.context.scene; rig = bpy.data.objects["RIG-Snow"]; body = bpy.data.objects["GEO-snow_body"]
for o in list(bpy.data.objects):
    if o.name.startswith(("GEO-sim_", "PROXY-")): bpy.data.objects.remove(o)
PB = rig.pose.bones
for side, sg in (("L", 1), ("R", -1)):
    PB[f"FK-UpperArm.{side}"].rotation_euler = (.1, 0, 1.3 * sg); PB[f"FK-Forearm.{side}"].rotation_euler = (.2, 0, 0)
bpy.context.view_layer.update()

# ---------- posed body proxy (stable topology) used for building and binding
proxy = body.copy(); proxy.data = body.data.copy(); proxy.name = "PROXY-sim_body"; sc.collection.objects.link(proxy)
for m in list(proxy.modifiers):
    if m.type not in ("ARMATURE", "CORRECTIVE_SMOOTH"): proxy.modifiers.remove(m)
proxy.hide_render = True
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); pe = proxy.evaluated_get(dg); pm = pe.to_mesh()
posed = [pe.matrix_world @ v.co for v in pm.vertices]; pe.to_mesh_clear()

# ---------- which body verts the hoodie covers (by skin weights): torso + arms, not hands/head/legs
vgn = {g.index: g.name for g in body.vertex_groups}
NO = ("DEF-Hand", "DEF-Wrist", "DEF-Finger", "DEF-Palm", "DEF-Head", "DEF-Thigh", "DEF-Knee", "DEF-Shin", "DEF-Foot", "DEF-Toe", "DEF-Jaw", "DEF-Lip", "DEF-Ear")
keep = [sum(g.weight for g in v.groups if vgn[g.group].startswith(NO)) < .2 for v in body.data.vertices]
neck = rig.matrix_world @ rig.data.bones["DEF-Neck"].head_local
pants = bpy.data.objects["GEO-snow_pants"]; ptop = max((pants.matrix_world @ Vector(c)).z for c in pants.bound_box)
HEM = ptop - .11; NECKZ = neck.z + .012

me = bpy.data.meshes.new("hoodie"); bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
for v in bm.verts: v.co = posed[v.index]
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context="VERTS")
for co, no in (((0, 0, HEM), (0, 0, 1)),):
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, NECKZ), plane_no=(0, 0, 1), clear_outer=True)
# cut sleeves at the wrists: remove anything beyond the wrist along each forearm
for side in ("L", "R"):
    wb = rig.pose.bones[f"DEF-Forearm2.{side}"]; tail = rig.matrix_world @ wb.tail; head = rig.matrix_world @ wb.head
    d = (tail - head).normalized(); cut = tail - d * .03
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=cut, plane_no=d, clear_outer=True)
# drop tiny islands
bm.verts.ensure_lookup_table(); seen = set(); comps = []
for v in bm.verts:
    if v in seen: continue
    st = [v]; c = []
    while st:
        x = st.pop()
        if x in seen: continue
        seen.add(x); c.append(x); st += [e.other_vert(x) for e in x.link_edges]
    comps.append(c)
big = max(comps, key=len)
bmesh.ops.delete(bm, geom=[v for c in comps if c is not big for v in c], context="VERTS")
# inflate + iron out anatomy (cartoon fabric = smooth volumes), keeping the open edges in place
bm.normal_update()
EDGE_D = {}
edge_rings = {v: 0 for v in bm.verts if v.is_boundary}; fr = list(edge_rings)
for d_ in (1, 2):
    nx = []
    for v in fr:
        for e in v.link_edges:
            o = e.other_vert(v)
            if o not in edge_rings: edge_rings[o] = d_; nx.append(o)
    fr = nx
for v in bm.verts:
    d_ = edge_rings.get(v, 3); v.co += v.normal * (.012 + .018 * min(1, d_ / 3))
for it in range(40):
    new = {}
    for v in bm.verts:
        w = 1.0 if v not in edge_rings else edge_rings[v] * .3
        if w == 0 or not v.link_edges: continue
        avg = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
        new[v] = v.co.lerp(avg, .5 * w)
    for v, c in new.items(): v.co = c
bm.normal_update()
for v in bm.verts:          # re-inflate after smoothing shrink, slightly roomier at the belly
    v.co += v.normal * (.006 + .01 * max(0, min(1, (NECKZ - .25 - v.co.z) / .2)))
# boxy cartoon torso: straighten the waist out to the chest width
ARMPIT = NECKZ - .2
tor = [v for v in bm.verts if abs(v.co.x) < .2 and v.co.z < ARMPIT]
chest = [v for v in bm.verts if abs(v.co.z - ARMPIT) < .02 and abs(v.co.x) < .2]
cw = max(abs(v.co.x) for v in chest) if chest else .16
cy = sum(v.co.y for v in chest) / max(1, len(chest)); cd = max(abs(v.co.y - cy) for v in chest) if chest else .1
for v in tor:
    f = min(1, (ARMPIT - v.co.z) / .12)
    tx = cw * .97 * (abs(v.co.x) / max(1e-6, cw)) ** .6 if abs(v.co.x) > .01 else v.co.x
    v.co.x = math.copysign(max(abs(v.co.x), abs(v.co.x) * (1 - f) + tx * f), v.co.x)
    dy = v.co.y - cy; v.co.y = cy + math.copysign(max(abs(dy), abs(dy) * (1 - f) + cd * .95 * (abs(dy) / max(1e-6, cd)) ** .6 * f), dy)
bm.to_mesh(me); bm.free()
hood = bpy.data.objects.new("GEO-sim_hoodie", me); sc.collection.objects.link(hood)
for p in me.polygons: p.use_smooth = True

# ---------- materials: soft cartoon cotton
def cotton(name, rgb, bump=.15):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = .78
    b.inputs["Sheen Weight"].default_value = .25; b.inputs["Sheen Tint"].default_value = (1, .4, .15, 1); b.inputs["Sheen Roughness"].default_value = .35
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 600; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .0004
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return m
ORANGE = cotton("sim.hoodie", (.62, .05, .002))
RIB = cotton("sim.rib", (.48, .035, .002), .3)
wv = RIB.node_tree.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 40; wv.bands_direction = "Z"
bp2 = RIB.node_tree.nodes.new("ShaderNodeBump"); bp2.inputs["Strength"].default_value = .35
RIB.node_tree.links.new(wv.outputs["Fac"], bp2.inputs["Height"]); RIB.node_tree.links.new(bp2.outputs["Normal"], RIB.node_tree.nodes["Principled BSDF"].inputs["Normal"])
STRING = cotton("sim.string", (.92, .9, .86)); AGLET = cotton("sim.aglet", (.12, .12, .13))
hood.data.materials.append(ORANGE)

# ---------- helpers
def loops_of(obj):
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.edges.ensure_lookup_table()
    used = set(); out = []
    for e in bm.edges:
        if not e.is_boundary or e.index in used: continue
        loop = [e.verts[0]]; cur = e.verts[1]; prev = e.verts[0]; used.add(e.index)
        while cur is not loop[0]:
            loop.append(cur); nxt = None
            for e2 in cur.link_edges:
                if e2.is_boundary and e2.index not in used: nxt = e2; break
            if nxt is None: break
            used.add(nxt.index); prev, cur = cur, nxt.other_vert(cur)
        out.append([v.co.copy() for v in loop])
    bm.free(); return out

def resample(pts, n, closed=True):
    pts = [Vector(p) for p in pts]
    if closed and len(pts) > 8:
        for _ in range(6):
            pts = [(pts[i - 1] + pts[i] * 2 + pts[(i + 1) % len(pts)]) / 4 for i in range(len(pts))]
    P = [Vector(p) for p in pts] + ([Vector(pts[0])] if closed else [])
    L = [0]
    for i in range(1, len(P)): L.append(L[-1] + (P[i] - P[i - 1]).length)
    out = []
    for k in range(n):
        t = L[-1] * k / (n if closed else n - 1); i = max(1, min(len(L) - 1, next((j for j in range(1, len(L)) if L[j] >= t), len(L) - 1)))
        f = (t - L[i - 1]) / max(1e-9, L[i] - L[i - 1]); out.append(P[i - 1].lerp(P[i], f))
    return out

def tube(name, pts, radius, mat, closed=True, rfun=None, squash=1.0, segs=14, n=None):
    pts = resample(pts, n or max(24, len(pts)), closed)
    bm = bmesh.new(); rings = []; N = len(pts)
    for i, p in enumerate(pts):
        a = pts[(i + 1) % N] if closed or i < N - 1 else pts[i]; b = pts[i - 1] if closed or i > 0 else pts[i]
        t = (a - b).normalized(); up = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))
        nrm = t.cross(up).normalized(); bin_ = t.cross(nrm).normalized()
        r = radius * (rfun(i / (N - 1 if not closed else N)) if rfun else 1)
        rings.append([bm.verts.new(p + (nrm * math.cos(2 * math.pi * j / segs) * squash + bin_ * math.sin(2 * math.pi * j / segs)) * r) for j in range(segs)])
    for i in range(N if closed else N - 1):
        A, B = rings[i], rings[(i + 1) % N]
        for j in range(segs): bm.faces.new((A[j], A[(j + 1) % segs], B[(j + 1) % segs], B[j]))
    if not closed:
        for R_ in (rings[0], rings[-1][::-1]): bm.faces.new(R_)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.data.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return ob

def bind(ob, sub=2, thick=0):
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        sd = ob.modifiers.new("SurfaceDeform", "SURFACE_DEFORM"); sd.target = proxy; sd.falloff = 4
        bpy.ops.object.surfacedeform_bind(modifier="SurfaceDeform")
    if thick: s = ob.modifiers.new("Thick", "SOLIDIFY"); s.thickness = thick; s.offset = 1
    ob.modifiers.new("Sub", "SUBSURF").render_levels = sub

# ---------- rolled edges on every opening (collar, cuffs, hem)
loops = loops_of(hood)
neck_loop = None
for L in loops:
    c = sum(L, Vector()) / len(L)
    if c.z > NECKZ - .06: neck_loop = L; tube("GEO-sim_collar", L, .016, RIB, squash=.8)
    elif abs(c.x) > .2: tube(f"GEO-sim_cuff{'L' if c.x > 0 else 'R'}", L, .016, RIB, squash=.9)
    else: tube("GEO-sim_hem", L, .02, RIB, squash=.85)

# ---------- hood: a fat soft roll lying behind the neck (classic cartoon "hood down")
if neck_loop:
    c = sum(neck_loop, Vector()) / len(neck_loop)
    back = [p for p in resample(neck_loop, 64)]
    ang = lambda p: math.atan2(p.x - c.x, p.y - c.y)            # 0 = straight back (+y)
    arc = sorted([p for p in back if abs(ang(p)) < 1.15], key=ang)
    arc = [p + (p - c).normalized() * .03 + Vector((0, .035, -.045)) for p in arc]
    tube("GEO-sim_hood", arc, .06, ORANGE, closed=False, squash=.7, segs=20,
         rfun=lambda t: .3 + .7 * math.sin(math.pi * t) ** .8, n=40)
    # drawstrings hanging from the front of the collar
    front = sorted(resample(neck_loop, 64), key=lambda p: p.y)[:12]
    for sx in (-1, 1):
        top = min(front, key=lambda p: abs(p.x - c.x - sx * .035))
        pts = []
        for t in np.linspace(0, 1, 12):
            q = top + Vector((sx * .004 * t, -.05, -.13 * t))
            ok, loc, nrm, _ = hood.closest_point_on_mesh(q)
            pts.append(loc + nrm * .009 if ok else q)
        tube(f"GEO-sim_string{sx:+d}", pts, .0045, STRING, closed=False, segs=10, n=12)
        tube(f"GEO-sim_aglet{sx:+d}", [pts[-1] + Vector((0, 0, .005)), pts[-1] + Vector((0, 0, -.018))], .0055, AGLET, closed=False, segs=10, n=4)

# ---------- pouch pocket: a soft rounded patch lifted off the belly, with a rolled opening lip
bm = bmesh.new(); bm.from_mesh(hood.data); bm.normal_update()
zc = HEM + .1; W, Hh = .12, .075
def inside(p):
    dx, dz = abs(p.x) / W, abs(p.z - zc) / Hh
    return p.y < 0 and (dx ** 4 + dz ** 4) < 1
geom_del = [f for f in bm.faces if not inside(f.calc_center_median())]
bmesh.ops.delete(bm, geom=geom_del, context="FACES")
for v in bm.verts:
    dx, dz = abs(v.co.x) / W, abs(v.co.z - zc) / Hh; e = max(0, 1 - (dx ** 4 + dz ** 4))
    v.co += v.normal * (.006 + .012 * e ** .5)
pme = bpy.data.meshes.new("pocket"); bm.to_mesh(pme); bm.free()
pocket = bpy.data.objects.new("GEO-sim_pocket", pme); sc.collection.objects.link(pocket); pocket.data.materials.append(ORANGE)
for p in pme.polygons: p.use_smooth = True
for L in loops_of(pocket): tube("GEO-sim_pocket_edge", L, .007, ORANGE, squash=.8)

# ---------- bind everything to the body so it follows any pose
for o in [o for o in bpy.data.objects if o.name.startswith("GEO-sim_")]:
    bind(o, sub=2, thick=.004 if o in (hood, pocket) else 0)

# hide the skin under the hoodie (posed-space coverage of the same verts)
cover = body.vertex_groups.get("sim_under_hoodie") or body.vertex_groups.new(name="sim_under_hoodie")
cover.remove(range(len(body.data.vertices)))
cover.add([i for i, k in enumerate(keep) if k and HEM + .03 < posed[i].z < NECKZ - .02], 1.0, "REPLACE")
mk = body.modifiers.get("Mask Hoodie")
if mk: mk.show_render = True
bpy.data.objects["GEO-snow_shirt"].hide_render = True

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
sc.render.filepath = OUT_PNG; bpy.ops.render.render(write_still=True)
print("DONE")
