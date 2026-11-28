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

## Hoodie (v4)
`fit_hoodie.py` fits a downloaded garment onto Sim. The steps: keep only the hoodie pieces, align by height and neck, align each sleeve to the real arm axis, push out intersections, sew the pattern seams, drape with a cloth simulation against a body proxy, trim the neck, smooth, add a collar, and bind with Surface Deform so it follows poses.

**Credit (CC-BY-4.0), required wherever the video is shared:**
This work is based on "Hoodie" (https://sketchfab.com/3d-models/hoodie-9140f9dde6124cbd8c4209ad7a3e09d8) by Ahmad Riazi (https://sketchfab.com/ahmadriazi) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/)

## Cartoon hoodie (v5, current)
`cartoon_hoodie.py` builds a stylized hoodie on the posed body. A smooth inflated shell with the anatomy ironed out, a boxy torso, and tapered sleeves. Rolled tubes form the collar, cuffs and hem, a soft roll behind the neck is the hood, and it has a pouch pocket and drawstrings laid on the surface. Everything is bound to a body proxy with Surface Deform. It's made entirely in code, so no extra credit is needed.
```bash
blender -b sim_v3.blend --python cartoon_hoodie.py -- sim_v5.blend preview.png
```
