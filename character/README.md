# Sim v3: the channel's character

Built from **Snow** by the Blender Foundation (CC-BY). Every video description must credit:
> Snow Rig © Blender Foundation | studio.blender.org

`build_sim.py` turns the stock rig into Sim: blond hair, fair warm skin and blue eyes (texture remaps), a relaxed pose, a smile from the face rig, an orange hoodie built from the body surface and skinned to the rig, and portrait lighting.

```bash
# Blender 4.2 LTS; the Snow rig comes from https://studio.blender.org/characters/snow/v3/
blender -b snow/snow_v03.blend --python build_sim.py -- sim_v3.blend preview.png
blender -b sim_v3.blend --python tee_variant.py      # same Sim in the original shirt, recolored orange
```
Rig notes: arms need `Properties["ik_*_upperarm"]=0` for FK. `FK-UpperArm.L` rotates on local Z (+ lowers the left arm, − for the right). `ACT-Lips_Corner.L/R` location Y+ makes a smile.
