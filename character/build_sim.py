# Build "Sim v3" from Blender Studio's Snow rig (CC-BY, (c) Blender Foundation | studio.blender.org):
# blond hair, fair skin, blue eyes, fitted orange hoodie, relaxed pose. Saves sim_v3.blend and a preview render.
import bpy, bmesh, math, sys, os
from mathutils import Vector
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT_BLEND = args[0] if args else "/home/user/blender/sim_v3.blend"
OUT_PNG = args[1] if len(args) > 1 else "/home/user/blender/sim_v3_preview.png"
sc = bpy.context.scene
rig = bpy.data.objects["RIG-Snow"]
for o in bpy.data.objects:
    if o.name.startswith("WGT-"): o.hide_render = True

# ---------------------------------------------------------------- color remaps
def lum_percentiles(img, lo=3, hi=97):
    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)
    px = px[px[:, 3] > .5][::7]
    l = px[:, 0] * .2126 + px[:, 1] * .7152 + px[:, 2] * .0722
    return float(np.percentile(l, lo)), float(np.percentile(l, hi))

def remap_texture(tree, tex, stops, keep_hue=0.0):
    """Insert BW -> MapRange(lo,hi) -> ColorRamp(stops) after an image texture's Color output."""
    lo, hi = lum_percentiles(tex.image)
    N, L = tree.nodes, tree.links
    bw = N.new("ShaderNodeRGBToBW"); mr = N.new("ShaderNodeMapRange"); cr = N.new("ShaderNodeValToRGB")
    mr.inputs["From Min"].default_value = lo; mr.inputs["From Max"].default_value = hi; mr.clamp = True
    el = cr.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = el.new(p); e.color = (*c, 1)
    outs = [l for l in L if l.from_node == tex and l.from_socket.name == "Color"]
    L.new(tex.outputs["Color"], bw.inputs[0]); L.new(bw.outputs[0], mr.inputs["Value"]); L.new(mr.outputs["Result"], cr.inputs["Fac"])
    for l in outs:
        to = l.to_socket; L.remove(l); L.new(cr.outputs["Color"], to)

SKIN = [(0, (.30, .14, .08)), (.45, (.64, .37, .23)), (1, (.88, .58, .42))]
SKIN_SSS = [(0, (.65, .22, .13)), (1, (.92, .45, .32))]
HAIR = [(0, (.30, .17, .06)), (.35, (.62, .43, .17)), (.7, (.86, .69, .38)), (1, (.98, .90, .63))]
trees = [m.node_tree for m in bpy.data.materials if m.use_nodes] + list(bpy.data.node_groups)
done = set()
for t in trees:
    for n in list(t.nodes):
        if n.type != "TEX_IMAGE" or not n.image or (t.as_pointer(), n.name) in done: continue
        nm = n.image.name
        if nm.startswith("skin_diffuse"): remap_texture(t, n, SKIN)
        elif nm.startswith("skin_sss_color"): remap_texture(t, n, SKIN_SSS)
        elif nm.startswith("hair_diffuse"): remap_texture(t, n, HAIR)
        elif nm.startswith("hair_sss_color"): remap_texture(t, n, [(0, (.55, .32, .10)), (1, (.95, .75, .40))])
        elif nm.startswith("eyes_diffuse"):
            hs = t.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Hue"].default_value = 1.0; hs.inputs["Saturation"].default_value = 1.25
            outs = [l for l in t.links if l.from_node == n and l.from_socket.name == "Color"]
            t.links.new(n.outputs["Color"], hs.inputs["Color"])
            for l in outs: to = l.to_socket; t.links.remove(l); t.links.new(hs.outputs["Color"], to)
        done.add((t.as_pointer(), n.name))
# ---------------------------------------------------------------- pose (relaxed, arms down)
P = rig.pose.bones["Properties"]
P["ik_left_upperarm"] = 0.0; P["ik_right_upperarm"] = 0.0
for side, sgn in (("L", 1), ("R", -1)):
    ua = rig.pose.bones[f"FK-UpperArm.{side}"]; ua.rotation_mode = "XYZ"; ua.rotation_euler = (.12, 0, 1.22 * sgn)
    fa = rig.pose.bones[f"FK-Forearm.{side}"]; fa.rotation_mode = "XYZ"; fa.rotation_euler = (.25, 0, 0)

for side in ("L", "R"):
    rig.pose.bones[f"ACT-Lips_Corner.{side}"].location = (0, .016, 0)
# ---------------------------------------------------------------- hoodie built from the body surface
body = bpy.data.objects["GEO-snow_body"]
vg_names = {g.index: g.name for g in body.vertex_groups}
TORSO = ("DEF-Chest", "DEF-RibCage", "DEF-Spine", "DEF-Hip_Center", "DEF-Shoulder", "DEF-UpperArm", "DEF-Forearm", "DEF-Neck", "DEF-Belly", "DEF-Pelvis", "DEF-Breast", "DEF-Clavicle")
NO = ("DEF-Hand", "DEF-Wrist", "DEF-Finger", "DEF-Palm", "DEF-Head", "DEF-Thigh", "DEF-Knee", "DEF-Shin", "DEF-Foot", "DEF-Toe", "DEF-Jaw", "DEF-Lip", "DEF-Ear")
me = body.data
z_hip = None
keep = []
for v in me.vertices:
    t = n_ = 0.0
    for g in v.groups:
        nm = vg_names[g.group]
        if nm.startswith(TORSO): t += g.weight
        if nm.startswith(NO): n_ += g.weight
    neck = sum(g.weight for g in v.groups if vg_names[g.group].startswith("DEF-Neck"))
    keep.append(n_ < .25)
hood = body.copy(); hood.data = body.data.copy(); hood.name = "GEO-sim_hoodie"; sc.collection.objects.link(hood)
bm = bmesh.new(); bm.from_mesh(hood.data); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context="VERTS")
# trim the bottom: hoodie hem just below the waistband
zs = [v.co.z for v in bm.verts]; zmin = min(zs)
pants = bpy.data.objects["GEO-snow_pants"]; ptop = max((pants.matrix_world @ Vector(c)).z for c in pants.bound_box)
hem = ptop - .10
nb = rig.data.bones["DEF-Neck"].head_local
g = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, hem), plane_no=(0, 0, 1), clear_inner=True)
g = bm.verts[:] + bm.edges[:] + bm.faces[:]
NECK_Z = nb.z + .015
bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, NECK_Z), plane_no=(0, 0, 1), clear_outer=True)
neck_r = float(np.mean([math.hypot(v.co.x - nb.x, v.co.y - nb.y) for v in bm.verts if abs(v.co.z - NECK_Z) < .004 and math.hypot(v.co.x - nb.x, v.co.y - nb.y) < .12] or [.07]))
bm.to_mesh(hood.data); bm.free()
for m in list(hood.modifiers): hood.modifiers.remove(m)
hood.data.materials.clear()
# fabric material
mat = bpy.data.materials.new("sim.hoodie"); mat.use_nodes = True; nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (.78, .085, .006, 1); bsdf.inputs["Roughness"].default_value = .85
bsdf.inputs["Sheen Weight"].default_value = .35; bsdf.inputs["Sheen Tint"].default_value = (1, .5, .3, 1); bsdf.inputs["Sheen Roughness"].default_value = .4
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900; nz.inputs["Detail"].default_value = 2
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = .25; bump.inputs["Distance"].default_value = .0008
nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
hood.data.materials.append(mat)
# loose fit + soft wrinkles, then skin to the rig, then thickness and smoothing
d1 = hood.modifiers.new("Fit", "DISPLACE"); d1.strength = .034; d1.mid_level = 0
tex = bpy.data.textures.new("folds", "CLOUDS"); tex.noise_scale = .06; tex.noise_depth = 2
d2 = hood.modifiers.new("Folds", "DISPLACE"); d2.texture = tex; d2.strength = .008; d2.texture_coords = "LOCAL"
am = hood.modifiers.new("Armature", "ARMATURE"); am.object = rig
# pin open edges so smoothing can't drag the neckline/hem/cuffs: weight 0 on the edge, ramping to 1 over 3 rings
bm = bmesh.new(); bm.from_mesh(hood.data); bm.verts.ensure_lookup_table()
ring = {v.index: 0 for v in bm.verts if v.is_boundary}; frontier = list(ring)
for d in (1, 2, 3):
    nxt = []
    for i in frontier:
        for e in bm.verts[i].link_edges:
            o = e.other_vert(bm.verts[i]).index
            if o not in ring: ring[o] = d; nxt.append(o)
    frontier = nxt
bm.free()
pin = hood.vertex_groups.new(name="smooth_pin"); pin.add(range(len(hood.data.vertices)), 1.0, "REPLACE")
for i, d in ring.items(): pin.add([i], d / 4, "REPLACE")
cs = hood.modifiers.new("CorrectiveSmooth", "CORRECTIVE_SMOOTH"); cs.iterations = 6; cs.use_only_smooth = False; cs.vertex_group = "smooth_pin"
sm = hood.modifiers.new("Smooth", "SMOOTH"); sm.factor = 1.0; sm.iterations = 14; sm.vertex_group = "smooth_pin"
so = hood.modifiers.new("Thickness", "SOLIDIFY"); so.thickness = .006; so.offset = 1
ss = hood.modifiers.new("Subdivision", "SUBSURF"); ss.levels = 1; ss.render_levels = 2
for p in hood.data.polygons: p.use_smooth = True

def boundary_loops(obj):
    """Return centers/radii of open boundary loops (sleeve ends, hem, neck) in rest pose."""
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.edges.ensure_lookup_table()
    bedges = [e for e in bm.edges if e.is_boundary]; seen = set(); loops = []
    for e in bedges:
        if e.index in seen: continue
        stack = [e]; vs = set();
        while stack:
            x = stack.pop()
            if x.index in seen: continue
            seen.add(x.index); vs.update([x.verts[0], x.verts[1]])
            for v in x.verts:
                for y in v.link_edges:
                    if y.is_boundary and y.index not in seen: stack.append(y)
        pts = np.array([v.co[:] for v in vs]); c = pts.mean(0); r = float(np.linalg.norm(pts - c, axis=1).mean())
        loops.append((Vector(c), r, len(vs)))
    bm.free(); return loops

def weighted_mesh(name, mesh_fn, group, mat, thickness=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); mesh_fn(bm); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.data.materials.append(mat)
    vg = ob.vertex_groups.new(name=group); vg.add(range(len(me.vertices)), 1.0, "REPLACE")
    a = ob.modifiers.new("Armature", "ARMATURE"); a.object = rig
    if thickness: s = ob.modifiers.new("Thick", "SOLIDIFY"); s.thickness = thickness
    ob.modifiers.new("Sub", "SUBSURF").render_levels = 2
    for p in ob.data.polygons: p.use_smooth = True
    return ob

rib = mat.copy(); rib.name = "sim.hoodie_rib"
rn = rib.node_tree; wv = rn.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 60; wv.wave_type = "BANDS"
b2 = rn.nodes.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = .4; rn.links.new(wv.outputs["Fac"], b2.inputs["Height"]); rn.links.new(b2.outputs["Normal"], rn.nodes["Principled BSDF"].inputs["Normal"])
rib.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.66, .07, .005, 1)

# cuffs + hem bands on the open loops
for c, r, n in boundary_loops(hood):
    if n < 12: continue
    if abs(c.x) > .35:   # sleeve end -> cuff at the wrist
        side = "L" if c.x > 0 else "R"
        def cuff(bm, c=c, r=r, side=side):
            bmesh.ops.create_cone(bm, cap_ends=False, segments=32, radius1=r + .036, radius2=r + .034, depth=.06)
            bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(math.pi / 2, 3, "Y"))
            bmesh.ops.translate(bm, verts=bm.verts, vec=c + Vector((.02 if side == "L" else -.02, 0, 0)))
        weighted_mesh(f"GEO-sim_cuff.{side}", cuff, f"DEF-Forearm2.{side}", rib, .008)
    elif False:          # hem band (disabled: the hoodie edge reads cleaner)
        def hemband(bm, c=c, r=r):
            bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=r + .036, radius2=r + .034, depth=.07)
            bmesh.ops.scale(bm, verts=bm.verts, vec=(1, .72, 1)); bmesh.ops.translate(bm, verts=bm.verts, vec=c + Vector((0, 0, .01)))
        weighted_mesh("GEO-sim_hem", hemband, "DEF-Hip_Center" if "DEF-Hip_Center" in body.vertex_groups else "DEF-RibCage", rib, .01)

# hood (rolled back behind the neck), kangaroo pocket, drawstrings
head = rig.data.bones["DEF-Neck"]; neck = rig.matrix_world @ head.head_local
def hood_fn(bm):     # bunched hood: a fat torus around the back and sides of the neck
    bmesh.ops.create_circle(bm, cap_ends=False, segments=48, radius=.105)
    ring = list(bm.verts)
    import mathutils
    res = bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=16, radius=1)
    bm.clear()
    seg, rings, R0, r0 = 48, 18, .105, .05
    verts = []
    for i in range(seg + 1):
        a = -math.pi * .82 + i / seg * math.pi * 1.64           # skip the front
        row = []
        for j in range(rings):
            b = j / rings * math.pi * 2
            rr = r0 * (1 + .25 * math.sin(a * 1.0 + 1.6))          # fuller at the back
            x = (R0 + rr * math.cos(b)) * math.sin(a); y = (R0 + rr * math.cos(b)) * math.cos(a) * 1.05; z = rr * math.sin(b) * .8
            row.append(bm.verts.new((nb.x + x, nb.y + y + .012, nb.z - .025 + z)))
        verts.append(row)
    for i in range(seg):
        for j in range(rings):
            bm.faces.new((verts[i][j], verts[i + 1][j], verts[i + 1][(j + 1) % rings], verts[i][(j + 1) % rings]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
def collar(bm):
    bmesh.ops.create_cone(bm, cap_ends=False, segments=64, radius1=neck_r + .085, radius2=neck_r + .03, depth=.075)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(1, .86, 1))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(nb.x, nb.y + .006, NECK_Z - .03))
weighted_mesh("GEO-sim_collar", collar, "DEF-Neck", rib, .012)
chest_front = min((hood.matrix_world @ v.co).y for v in hood.data.vertices if abs(v.co.x) < .05 and abs(v.co.z - (hem + .14)) < .04)
pk = hood.copy(); pk.data = hood.data.copy(); pk.name = "GEO-sim_pocket"; sc.collection.objects.link(pk)
bm = bmesh.new(); bm.from_mesh(pk.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not (abs(f.calc_center_median().x) < .11 and hem + .06 < f.calc_center_median().z < hem + .19 and f.calc_center_median().y < -.02)], context="FACES")
bm.to_mesh(pk.data); bm.free()
pk.modifiers["Fit"].strength = .041
white = bpy.data.materials.new("sim.string"); white.use_nodes = True; white.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.95, .93, .9, 1)
for sx in (-.035, .035):
    def string(bm, sx=sx):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=.0038, radius2=.0038, depth=.15)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(neck.x + sx, chest_front + .004, neck.z - .13))
    weighted_mesh(f"GEO-sim_string{sx:+.2f}", string, "DEF-Chest", white)

# hide body skin exactly where the hoodie covers it
cover = body.vertex_groups.new(name="sim_under_hoodie")
cover.add([i for i, k in enumerate(keep) if k and hem + .03 < body.data.vertices[i].co.z < NECK_Z - .02], 1.0, "REPLACE")
mk = body.modifiers.new("Mask Hoodie", "MASK"); mk.vertex_group = "sim_under_hoodie"; mk.invert_vertex_group = True
while body.modifiers.find("Mask Hoodie") > body.modifiers.find("Armature") + 1:
    bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_move_up(modifier="Mask Hoodie")
# hide the original t-shirt
bpy.data.objects["GEO-snow_shirt"].hide_render = True
for m in body.modifiers:
    if m.type == "MASK" and m.name == "Mask Body": m.show_render = True; m.show_viewport = True
    elif m.type == "MASK": m.show_render = False; m.show_viewport = False

# ---------------------------------------------------------------- portrait lighting + camera
for o in list(bpy.data.objects):
    if o.type == "LIGHT": bpy.data.objects.remove(o)
def area(name, loc, energy, color, size):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob); ob.location = loc
    d = Vector((0, 0, 1.45)) - Vector(loc); ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); return ob
area("Key", (-1.6, -2.2, 2.3), 260, (1, .92, .84), 1.6)
area("Fill", (2.0, -2.0, 1.4), 70, (.85, .9, 1), 2.0)
area("Rim", (1.2, 1.8, 2.4), 320, (.75, .85, 1), 1.0)
area("RimL", (-1.4, 1.6, 2.0), 160, (1, .85, .7), 1.0)
w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.20, .27, .38, 1); bg.inputs[1].default_value = .45
cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 70; cam.location = (.95, -3.2, 1.45); tgt = Vector((0, 0, 1.33))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.dof.use_dof = True; cd.dof.focus_distance = (tgt - cam.location).length - .1; cd.dof.aperture_fstop = 2.2
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
sc.render.resolution_x = 1080; sc.render.resolution_y = 1350
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
sc.render.filepath = OUT_PNG; bpy.ops.render.render(write_still=True)
print("DONE")
