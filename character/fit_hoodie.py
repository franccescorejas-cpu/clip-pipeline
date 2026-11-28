# Fit the CC-BY Sketchfab "Hoodie" by Ahmad Riazi onto Sim v3 (sim_v3.blend), recolor orange, bind to the body.
# Credit: "Hoodie" (https://sketchfab.com/3d-models/hoodie-9140f9dde6124cbd8c4209ad7a3e09d8) by Ahmad Riazi, CC-BY-4.0
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
OUT_BLEND, OUT_PNG = args[0], args[1]
KEEP_HOOD = len(args) > 2 and args[2] == "hood"
sc = bpy.context.scene; rig = bpy.data.objects["RIG-Snow"]; body = bpy.data.objects["GEO-snow_body"]
for o in list(bpy.data.objects):
    if o.name.startswith("GEO-sim_"): bpy.data.objects.remove(o)

P_ = rig.pose.bones
FINAL_ARM = P_["FK-UpperArm.L"].rotation_euler.z
for side, sg in (("L", 1), ("R", -1)): P_[f"FK-UpperArm.{side}"].rotation_euler.z = 1.36 * sg; P_[f"FK-Forearm.{side}"].rotation_euler.x = .05
bpy.context.view_layer.update()
# --- body proxy for binding: same body, rig-deformed only (no masks/subsurf so topology is stable)
proxy = body.copy(); proxy.data = body.data.copy(); proxy.name = "PROXY-sim_body"; sc.collection.objects.link(proxy)
for m in list(proxy.modifiers):
    if m.type not in ("ARMATURE", "CORRECTIVE_SMOOTH"): proxy.modifiers.remove(m)
proxy.hide_render = True
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
pe = proxy.evaluated_get(dg); P = np.array([pe.matrix_world @ v.co for v in pe.to_mesh().vertices]); pe.to_mesh_clear()

# --- import the garment and keep only hoodie pieces
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath="/home/user/blender/hoodie_src/scene.gltf")
new = [o for o in bpy.data.objects if o not in before]
garm = [o for o in new if o.type == "MESH" and len(o.data.vertices) == 11157][0]
manq = [o for o in new if o.type == "MESH" and len(o.data.vertices) == 7104][0]
for o in new:
    if o not in (garm, manq) and o.type == "MESH": bpy.data.objects.remove(o)
import mathutils
for o in (garm, manq):
    mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = mathutils.Matrix.Identity(4)
for o in list(bpy.data.objects):
    if o.type == "EMPTY" and o in new: bpy.data.objects.remove(o)
garm.name = "GEO-sim_hoodie"
bm = bmesh.new(); bm.from_mesh(garm.data); bm.verts.ensure_lookup_table()
seen = set(); drop = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; comp = []
    while st:
        x = st.pop()
        if x.index in seen: continue
        seen.add(x.index); comp.append(x); st += [e.other_vert(x) for e in x.link_edges]
    zs = [c.co.z for c in comp]; zmin, zmax = min(zs), max(zs)
    is_hoodie = zmin >= .915 and (zmax > 1.2 or zmax < 1.02)
    is_hood = zmin > 1.5 and zmax > 1.8
    is_string = len(comp) < 40
    if not is_hoodie or (is_hood and not KEEP_HOOD) or (is_string and not KEEP_HOOD): drop += comp
bmesh.ops.delete(bm, geom=drop, context="VERTS"); bm.to_mesh(garm.data); bm.free()

# --- align mannequin+hoodie to Sim (uniform scale by height, match neck and torso center)
M = np.array([v.co[:] for v in manq.data.vertices])
def neck_z(A, z0, z1):
    best = None
    for z in np.arange(z0, z1, .01):
        sl = A[(A[:, 2] > z - .005) & (A[:, 2] < z + .005) & (np.abs(A[:, 0]) < .12)]
        if len(sl) > 6:
            w = np.ptp(sl[:, 0])
            if best is None or w < best[0]: best = (w, z)
    return best[1]
mh = M[:, 2].max() - M[:, 2].min(); sh = P[:, 2].max() - P[:, 2].min(); k = sh / mh
mneck = neck_z(M, 1.45, 1.75); sneck = neck_z(P, 1.35, 1.6)
mc = np.median(M[(M[:, 2] > mneck - .4) & (M[:, 2] < mneck - .1) & (np.abs(M[:, 0]) < .18)][:, :2], 0)
sc_ = np.median(P[(P[:, 2] > sneck - .4) & (P[:, 2] < sneck - .1) & (np.abs(P[:, 0]) < .18)][:, :2], 0)
def xf(co): return Vector(((co[0] - mc[0]) * k + sc_[0], (co[1] - mc[1]) * k + sc_[1], (co[2] - mneck) * k + sneck))
for o in (garm, manq):
    for v in o.data.vertices: v.co = xf(v.co)
print("FIT k", round(k, 3), "necks", round(mneck, 3), round(sneck, 3))
bpy.data.objects.remove(manq)
# --- align each sleeve (+ its cuff) to Sim's actual arm: direction, length and girth
vgn = {g.index: g.name for g in proxy.vertex_groups}
def arm_pts(side):
    idx = [v.index for v in proxy.data.vertices if sum(g.weight for g in v.groups if vgn[g.group].startswith(("DEF-UpperArm", "DEF-Forearm")) and vgn[g.group].endswith(side)) > .6]
    return P[idx]
bm = bmesh.new(); bm.from_mesh(garm.data); bm.verts.ensure_lookup_table()
seen = set(); comps = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; comp = []
    while st:
        x = st.pop()
        if x.index in seen: continue
        seen.add(x.index); comp.append(x); st += [e.other_vert(x) for e in x.link_edges]
    comps.append(comp)
torso_hw = .2
for side, sg in (("L", 1), ("R", -1)):
    sl = [c for c in comps if np.mean([v.co.x for v in c]) * sg > torso_hw * .9 and len(c) > 300]
    cuffs = [c for c in comps if np.mean([v.co.x for v in c]) * sg > torso_hw and len(c) < 300 and len(c) > 60]
    if not sl: continue
    S = np.array([v.co[:] for c in sl for v in c]); A = arm_pts(side)
    def axis(X):
        c = X.mean(0); u, sv, vt = np.linalg.svd(X - c); d = vt[0]; d = d if d[2] < 0 else -d; return c, d
    sc_c, sd = axis(S); ac, ad = axis(A)
    s_top = sc_c + sd * (S - sc_c) @ sd .__class__((S - sc_c) @ sd).min() if False else sc_c + sd * ((S - sc_c) @ sd).min()
    a_proj = (A - ac) @ ad; a_top = ac + ad * a_proj.min(); a_len = np.ptp(a_proj)
    s_len = np.ptp((S - sc_c) @ sd)
    s_rad = np.median(np.linalg.norm((S - sc_c) - np.outer((S - sc_c) @ sd, sd), axis=1))
    a_rad = np.median(np.linalg.norm((A - ac) - np.outer((A - ac) @ ad, ad), axis=1))
    rot = Vector(sd).rotation_difference(Vector(ad)).to_matrix()
    L = (a_len * .97) / s_len; Rr = max(1.0, (a_rad + .03) / s_rad)
    for c in sl + cuffs:
        for v in c:
            p = np.array(v.co[:]) - s_top; t = p @ sd; r = p - t * sd
            q = t * L * sd + r * Rr
            v.co = Vector(a_top) + rot @ Vector(q)
    print("SLEEVE", side, "len", round(L, 2), "rad", round(Rr, 2))
bm.to_mesh(garm.data); bm.free()
# weld the sewn pattern seams so the pieces act as one garment
bm = bmesh.new(); bm.from_mesh(garm.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0015); bm.to_mesh(garm.data); bm.free()
for v in garm.data.vertices:
    v.co.x = sc_[0] + (v.co.x - sc_[0]) * 1.08 if abs(v.co.x - sc_[0]) < .22 else v.co.x
    v.co.y = sc_[1] + (v.co.y - sc_[1]) * 1.12
# --- start loose (no intersections), then drape with a cloth simulation against the body
sw = garm.modifiers.new("PushOut", "SHRINKWRAP"); sw.target = proxy; sw.wrap_method = "NEAREST_SURFACEPOINT"; sw.wrap_mode = "OUTSIDE_SURFACE"; sw.offset = .025
with bpy.context.temp_override(object=garm, active_object=garm, selected_objects=[garm]):
    bpy.ops.object.modifier_apply(modifier="PushOut")
# sew sleeves back to the armholes: loose edges between nearby boundary verts of different pieces
bm = bmesh.new(); bm.from_mesh(garm.data); bm.verts.ensure_lookup_table()
bv = [v for v in bm.verts if v.is_boundary]
from mathutils import kdtree
kd = kdtree.KDTree(len(bv))
for i, v in enumerate(bv): kd.insert(v.co, i)
kd.balance()
comp = {}; cid = 0
for v in bm.verts:
    if v.index in comp: continue
    st = [v]
    while st:
        x = st.pop()
        if x.index in comp: continue
        comp[x.index] = cid; st += [e.other_vert(x) for e in x.link_edges]
    cid += 1
sewn = 0
for v in bv:
    best = None
    for co, j, d in kd.find_n(v.co, 12):
        w = bv[j]
        if comp[w.index] != comp[v.index] and d < .1 and (best is None or d < best[1]): best = (w, d)
    if best:
        try: bm.edges.new((v, best[0])); sewn += 1
        except ValueError: pass
bm.to_mesh(garm.data); bm.free(); print("SEWN", sewn)
# pin: collar/hood seam region stays put so the garment hangs from the shoulders
pin = garm.vertex_groups.new(name="pin")
nz = max(v.co.z for v in garm.data.vertices)
pin.add([v.index for v in garm.data.vertices if v.co.z > nz - .012], .6, "REPLACE")
col = proxy.modifiers.new("Collision", "COLLISION"); proxy.collision.thickness_outer = .006; proxy.collision.cloth_friction = 5
cl = garm.modifiers.new("Cloth", "CLOTH"); cs = cl.settings
cs.quality = 6; cs.mass = .25; cs.tension_stiffness = 12; cs.compression_stiffness = 12; cs.shear_stiffness = 6; cs.bending_stiffness = .6
cs.shrink_min = 0; cs.vertex_group_mass = "pin"; cs.use_sewing_springs = True; cs.sewing_force_max = 20
cl.collision_settings.distance_min = .006; cl.collision_settings.use_self_collision = False
cl.point_cache.frame_start = 1; cl.point_cache.frame_end = 45
for f in range(1, 46):
    sc.frame_set(f)
with bpy.context.temp_override(object=garm, active_object=garm, selected_objects=[garm]):
    bpy.ops.object.modifier_apply(modifier="Cloth")
proxy.modifiers.remove(col)
# trim the stand-up hood seam at the back of the neck, then smooth out collision lumps (edges pinned)
neckz = (rig.matrix_world @ rig.data.bones["DEF-Neck"].head_local).z
bm = bmesh.new(); bm.from_mesh(garm.data)
g = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, neckz + .035), plane_no=(0, 0, 1), clear_outer=True)
bm.to_mesh(garm.data); bm.free()
bm = bmesh.new(); bm.from_mesh(garm.data); bm.verts.ensure_lookup_table()
edge = {v.index for v in bm.verts if v.is_boundary}; bm.free()
sg = garm.vertex_groups.new(name="smooth"); sg.add(range(len(garm.data.vertices)), 1.0, "REPLACE"); sg.add(list(edge), 0.0, "REPLACE")
smo = garm.modifiers.new("Unlump", "SMOOTH"); smo.factor = .7; smo.iterations = 6; smo.vertex_group = "smooth"
with bpy.context.temp_override(object=garm, active_object=garm, selected_objects=[garm]):
    bpy.ops.object.modifier_apply(modifier="Unlump")
# drop sewing edges (loose) now that the shape is set
bm = bmesh.new(); bm.from_mesh(garm.data); bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES"); bm.to_mesh(garm.data); bm.free()
sc.frame_set(1)
with bpy.context.temp_override(object=garm, active_object=garm, selected_objects=[garm]):
    sd = garm.modifiers.new("SurfaceDeform", "SURFACE_DEFORM"); sd.target = proxy; sd.falloff = 4
    bpy.ops.object.surfacedeform_bind(modifier="SurfaceDeform")
Gn = np.array([v.co[:] for v in garm.data.vertices]); top = Gn[Gn[:, 2] > Gn[:, 2].max() - .02]
cx, cy = np.median(top[:, 0]), np.median(top[:, 1]); rr = np.median(np.hypot(top[:, 0] - cx, top[:, 1] - cy))
cme = bpy.data.meshes.new("collar"); bmc = bmesh.new()
bmesh.ops.create_cone(bmc, cap_ends=False, segments=64, radius1=rr + .004, radius2=rr - .006, depth=.035)
bmesh.ops.translate(bmc, verts=bmc.verts, vec=(cx, cy, Gn[:, 2].max() - .006)); bmc.to_mesh(cme); bmc.free()
collar = bpy.data.objects.new("GEO-sim_collar", cme); sc.collection.objects.link(collar); collar.data.materials.append(garm.data.materials[0])
with bpy.context.temp_override(object=collar, active_object=collar, selected_objects=[collar]):
    c2 = collar.modifiers.new("SurfaceDeform", "SURFACE_DEFORM"); c2.target = proxy; bpy.ops.object.surfacedeform_bind(modifier="SurfaceDeform")
collar.modifiers.new("Thick", "SOLIDIFY").thickness = .01; collar.modifiers.new("Sub", "SUBSURF").render_levels = 2
for p in cme.polygons: p.use_smooth = True
so = garm.modifiers.new("Thickness", "SOLIDIFY"); so.thickness = .004; so.offset = 1
garm.modifiers.new("Sub", "SUBSURF").render_levels = 1
for p in garm.data.polygons: p.use_smooth = True

# --- recolor to brand orange, keeping the fabric detail from the texture's luminance
m = garm.data.materials[0]; nt = m.node_tree
bsdf = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"][0]
tex = [n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and "baseColor" in n.image.name][0]
px = np.array(tex.image.pixels[:], dtype=np.float32).reshape(-1, 4)[::11]; l = px[:, 0] * .21 + px[:, 1] * .72 + px[:, 2] * .07
bw_ = nt.nodes.new("ShaderNodeRGBToBW"); mr = nt.nodes.new("ShaderNodeMapRange"); cr = nt.nodes.new("ShaderNodeValToRGB")
mr.inputs["From Min"].default_value = float(np.percentile(l, 2)); mr.inputs["From Max"].default_value = float(np.percentile(l, 98))
cr.color_ramp.elements[0].color = (.40, .035, .003, 1); cr.color_ramp.elements[1].color = (.92, .17, .02, 1)
nt.links.new(tex.outputs["Color"], bw_.inputs[0]); nt.links.new(bw_.outputs[0], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
for l_ in list(nt.links):
    if l_.to_node == bsdf and l_.to_socket.name == "Base Color": nt.links.remove(l_)
nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = .9; bsdf.inputs["Sheen Weight"].default_value = .3; bsdf.inputs["Sheen Tint"].default_value = (1, .55, .35, 1)
m.use_backface_culling = False

# --- keep the hidden-skin mask in sync (torso+arms hidden under the hoodie)
for mo in body.modifiers:
    if mo.name == "Mask Hoodie": mo.show_render = True
bpy.data.objects["GEO-snow_shirt"].hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
sc.render.filepath = OUT_PNG; bpy.ops.render.render(write_still=True)
print("DONE")
