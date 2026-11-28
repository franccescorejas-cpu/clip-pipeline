import bpy
sc=bpy.context.scene
for o in bpy.data.objects:
    if o.name.startswith("GEO-sim_"): o.hide_render=True
sh=bpy.data.objects["GEO-snow_shirt"]; sh.hide_render=False
b=bpy.data.objects["GEO-snow_body"]
for m in b.modifiers:
    if m.name=="Mask Hoodie": m.show_render=False
m=bpy.data.materials["snow.shirt"]; n=[x for x in m.node_tree.nodes if x.type=="BSDF_PRINCIPLED"][0]
tex=[x for x in m.node_tree.nodes if x.type=="TEX_IMAGE" and "diffuse" in x.image.name][0]
import numpy as np
px=np.array(tex.image.pixels[:],dtype=np.float32).reshape(-1,4)[::9]; l=px[:,0]*.21+px[:,1]*.72+px[:,2]*.07
bw=m.node_tree.nodes.new("ShaderNodeRGBToBW"); mr=m.node_tree.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value=float(np.percentile(l,3)); mr.inputs["From Max"].default_value=float(np.percentile(l,97))
mix=m.node_tree.nodes.new("ShaderNodeValToRGB"); e=mix.color_ramp.elements; e[0].color=(.42,.04,.004,1); e[1].color=(.95,.2,.03,1)
m.node_tree.links.new(tex.outputs["Color"],bw.inputs[0]); m.node_tree.links.new(bw.outputs[0],mr.inputs["Value"]); m.node_tree.links.new(mr.outputs["Result"],mix.inputs["Fac"])
for l in list(m.node_tree.links):
    if l.to_node==n and l.to_socket.name=="Base Color": m.node_tree.links.remove(l)
m.node_tree.links.new(mix.outputs["Color"],n.inputs["Base Color"])
sc.render.filepath="/home/user/blender/sim_v3_tee.png"; bpy.ops.render.render(write_still=True)
