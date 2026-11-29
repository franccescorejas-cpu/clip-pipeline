// Bio engine: pharma-grade building blocks shared by episodes.
// stage with ambient occlusion + AgX grade, real-protein molecular surfaces, ligands, translucent cells,
// myelinated nerve fibers with travelling signals, small-molecule models, bokeh dust, and word-cue timing.
import * as THREE from "three";
import { GTAOPass } from "three/addons/postprocessing/GTAOPass.js";
import { createStage, glowTexture, rnd, reseed, smooth, clamp } from "/engine/core.js";
export const GLOW = glowTexture();
export const V = (x, y, z) => new THREE.Vector3(x, y, z);

// --- stage: core stage + GTAO (contact shadows) + AgX tone mapping
export function bioStage(el, { ao = true } = {}) {
  const st = createStage(el); st.renderer.toneMapping = THREE.AgXToneMapping; st.renderer.toneMappingExposure = .95;
  if (ao) { st.gtao = new GTAOPass(new THREE.Scene(), st.camera, 1080, 1920); st.gtao.updateGtaoMaterial({ radius: 4, distanceExponent: 1.4, thickness: 2.5, scale: 1.2 }); st.composer.insertPass(st.gtao, 1); }
  if (st.gtao) {   // the AO depth/normal pass must ignore glows (sprites, points, additive shells) or they cast rectangular shadows
    const orig = st.gtao.render.bind(st.gtao);
    st.gtao.render = (...args) => { const hid = []; st.gtao.scene.traverse(o => { if (o.visible && (o.isSprite || o.isPoints || (o.material && (o.material.blending === THREE.AdditiveBlending || o.material.transparent)))) { o.visible = false; hid.push(o); } });
      orig(...args); hid.forEach(o => o.visible = true); };
  }
  const base = st.render.bind(st);
  st.render = (scene, t, look = {}) => { if (st.gtao) { st.gtao.scene = scene; st.gtao.enabled = look.ao !== false; } base(scene, t, look); };
  return st;
}
// --- word cues: build passes {name: seconds-from-segment-start}; fall back to defaults
export function cues(defaults) { const Q = new URLSearchParams(location.search); let c = {}; try { c = JSON.parse(Q.get("cues") || "{}"); } catch (e) {} return new Proxy(defaults, { get: (o, k) => (k in c ? c[k] : o[k]) }); }

// --- pharma material: physical + fresnel rim in the surface's own color
export function pharmaMat(color, { rim = 1.05, rough = .32, clear = .9, emissive = 0, emissiveCol } = {}) {
  const m = new THREE.MeshPhysicalMaterial({ color, roughness: rough, clearcoat: clear, clearcoatRoughness: .2, sheen: 1, sheenRoughness: .35, sheenColor: new THREE.Color(0xffffff),
    emissive: emissiveCol ?? color, emissiveIntensity: emissive });
  m.userData.rim = { value: rim };
  m.onBeforeCompile = sh => { sh.uniforms.rimK = m.userData.rim; sh.fragmentShader = "uniform float rimK;\n" + sh.fragmentShader.replace("#include <opaque_fragment>",
    "float fr=pow(max(1.-abs(dot(normalize(vNormal),normalize(vViewPosition))),0.),2.4); outgoingLight+=diffuseColor.rgb*fr*rimK;\n#include <opaque_fragment>"); };
  return m;
}
// --- real protein surface (from assets/pdb/*_surf.json) ; returns group with per-chain meshes
export async function proteinSurface(id, colors) {
  const S = await (await fetch(`/assets/pdb/${id}_surf.json`)).json(); const g = new THREE.Group(); let k = 0;
  for (const ch in S) { const m = S[ch]; const bg = new THREE.BufferGeometry(); bg.setAttribute("position", new THREE.Float32BufferAttribute(m.v, 3)); bg.setAttribute("normal", new THREE.Float32BufferAttribute(m.n, 3)); bg.setIndex(m.f);
    g.add(new THREE.Mesh(bg, pharmaMat(colors[k++ % colors.length]))); }
  return g;
}
// --- ball-and-stick ligand from atoms [[x,y,z,el,...]], auto bonds by distance; glowing
const ELC = { C: 0xffc24a, O: 0xff4a4a, N: 0x4a8bff, S: 0xffe14a, H: 0xffffff };
export function ballStick(atoms, { scale = 1, glow = 0xffb020, emissive = 1.2, radius = .42 } = {}) {
  const g = new THREE.Group(); const P = atoms.map(a => V(a[0], a[1], a[2])); const c = P.reduce((s, p) => s.add(p), V(0, 0, 0)).divideScalar(P.length);
  const sg = new THREE.SphereGeometry(1, 24, 16), cg = new THREE.CylinderGeometry(.13, .13, 1, 12);
  atoms.forEach((a, i) => { const col = ELC[a[3]] ?? 0xffffff; const m = new THREE.Mesh(sg, new THREE.MeshPhysicalMaterial({ color: col, emissive: col, emissiveIntensity: emissive * .5, roughness: .25, clearcoat: 1 }));
    m.position.copy(P[i]).sub(c); m.scale.setScalar(a[3] === "H" ? radius * .6 : radius); g.add(m); });
  for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) { const d = P[i].distanceTo(P[j]); if (d < 1.75) {
    const m = new THREE.Mesh(cg, new THREE.MeshStandardMaterial({ color: 0xe8e8f0, emissive: glow, emissiveIntensity: .25, roughness: .4 }));
    m.position.copy(P[i]).add(P[j]).multiplyScalar(.5).sub(c); m.scale.set(1, d, 1); m.quaternion.setFromUnitVectors(V(0, 1, 0), P[j].clone().sub(P[i]).normalize()); g.add(m); } }
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color: glow, transparent: true, opacity: .55, blending: THREE.AdditiveBlending, depthWrite: false })); sp.scale.setScalar(9); g.add(sp);
  g.scale.setScalar(scale); g.userData.glow = sp; return g;
}
// --- simple chain molecules (2D-ish skeletons with zigzag), for arachidonic acid / prostaglandin
export function chainMolecule(kind) {
  const at = []; const zig = (n, x0, y0, dir, z = 0) => { const out = []; for (let i = 0; i < n; i++) out.push([x0 + dir * i * 1.25, y0 + (i % 2 ? .72 : 0), z, "C"]); return out; };
  if (kind === "AA") {   // arachidonic acid: 20 carbons, carboxyl head, kinked chain
    let x = 0, y = 0, ang = 0; for (let i = 0; i < 20; i++) { at.push([x, y, Math.sin(i * .7) * .4, "C"]); const kink = [5, 8, 11, 14].includes(i) ? .55 : 0; ang += (i % 2 ? .52 : -.52) + kink * .3; x += Math.cos(ang) * 1.3; y += Math.sin(ang) * 1.3; }
    at.push([at[0][0] - .9, at[0][1] + 1, 0, "O"], [at[0][0] - .9, at[0][1] - 1, 0, "O"]);
  } else {               // prostaglandin (PGE2-like): 5-ring with ketone + hydroxyl, two side chains
    const ring = []; for (let k = 0; k < 5; k++) { const a = k / 5 * 6.283 + .3; ring.push([Math.cos(a) * 1.2, Math.sin(a) * 1.2, 0, "C"]); } at.push(...ring);
    at.push([ring[1][0] * 2, ring[1][1] * 2, 0, "O"], [ring[3][0] * 2, ring[3][1] * 2, 0, "O"]);
    at.push(...zig(7, ring[0][0] + 1.2, ring[0][1] + .4, 1, .3)); at.push([ring[0][0] + 1.2 + 7.5, ring[0][1] + 1.4, .3, "O"], [ring[0][0] + 1.2 + 7.6, ring[0][1] - .4, .3, "O"]);
    at.push(...zig(8, ring[4][0] + 1.2, ring[4][1] - .9, 1, -.3)); at.push([ring[4][0] + 1.2 + 3.75, ring[4][1] - 2.3, -.3, "O"]);
  }
  return at;
}
// --- translucent cell: fresnel membrane with lipid texture + nucleus
export function cell(radius, color = 0x2ec4ff, { nucleus = 0xff3d9a, op = 1 } = {}) {
  const g = new THREE.Group(); const U = { col: { value: new THREE.Color(color) }, t: { value: 0 }, op: { value: op }, tear: { value: 0 } };
  const mem = new THREE.Mesh(new THREE.IcosahedronGeometry(radius, 6), new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    vertexShader: `uniform float t; varying vec3 vN; varying vec3 vV; varying vec3 vP; float h(vec3 p){return fract(sin(dot(p,vec3(12.9,78.2,37.7)))*43758.5);}
      void main(){ vP=position; vec3 p=position*(1.+.035*sin(position.x*2.1+t)+.03*sin(position.y*2.7-t*.8)); vec4 mv=modelViewMatrix*vec4(p,1.); vV=-mv.xyz; vN=normalMatrix*normal; gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `uniform vec3 col; uniform float op,tear; varying vec3 vN; varying vec3 vV; varying vec3 vP;
      void main(){ float fr=pow(max(1.-abs(dot(normalize(vN),normalize(vV))),0.),2.2); float lip=.75+.25*sin(vP.x*9.)*sin(vP.y*9.)*sin(vP.z*9.);
        float hole=tear>0.?smoothstep(.8-tear*.6,.82-tear*.6,normalize(vP).x):0.; gl_FragColor=vec4(col*(.04+fr*.8)*lip*op*(1.-hole),1.); }` }));
  g.add(mem);
  const nuc = new THREE.Mesh(new THREE.IcosahedronGeometry(radius * .34, 4), pharmaMat(nucleus, { rim: 1.2, emissive: .15 })); nuc.position.set(radius * .15, radius * .1, 0); g.add(nuc);
  reseed(Math.floor(radius * 97)); for (let i = 0; i < 10; i++) { const o = new THREE.Mesh(new THREE.CapsuleGeometry(radius * .04, radius * .14, 6, 10), pharmaMat(0xffb020, { rim: 1, emissive: .2 }));
    const d = V(rnd() - .5, rnd() - .5, rnd() - .5).normalize().multiplyScalar(radius * (.45 + rnd() * .35)); o.position.copy(d); o.rotation.set(rnd() * 6, rnd() * 6, 0); g.add(o); }
  g.userData.U = U; return g;
}
// --- myelinated nerve fiber along a curve, with travelling signal pulses
export function nerve(points, { r = .35, col = 0xffd27a, myelin = 0x3a6cff } = {}) {
  const curve = new THREE.CatmullRomCurve3(points); const g = new THREE.Group(); const L = curve.getLength();
  const axonU = { t: { value: 0 }, heat: { value: 0 }, pulses: { value: new Float32Array(8).fill(-1) }, col: { value: new THREE.Color(col) } };
  const axon = new THREE.Mesh(new THREE.TubeGeometry(curve, 400, r * .45, 20), new THREE.ShaderMaterial({ uniforms: axonU,
    vertexShader: `varying vec2 vUv; varying vec3 vN; varying vec3 vV; void main(){ vUv=uv; vec4 mv=modelViewMatrix*vec4(position,1.); vV=-mv.xyz; vN=normalMatrix*normal; gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `uniform float t,heat; uniform float pulses[8]; uniform vec3 col; varying vec2 vUv; varying vec3 vN; varying vec3 vV;
      void main(){ float fr=pow(max(1.-abs(dot(normalize(vN),normalize(vV))),0.),1.5); float p=0.; for(int i=0;i<8;i++){ if(pulses[i]>=0.) p+=exp(-((vUv.x-pulses[i])*60.)*((vUv.x-pulses[i])*60.)); }
        vec3 base=mix(vec3(.25,.12,.35),vec3(.9,.2,.25),heat)*(.35+fr); gl_FragColor=vec4(base+col*p*3.,1.); }` }));
  g.add(axon);
  const segs = Math.floor(L / (r * 4.2)); const myM = pharmaMat(myelin, { rim: .7, rough: .3, clear: .6 }); myM.transparent = true; myM.opacity = .8;
  for (let i = 1; i < segs; i++) { const u = i / segs; const p = curve.getPointAt(u), tg = curve.getTangentAt(u); const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, r * 2.6, 8, 24), myM);
    m.position.copy(p); m.quaternion.setFromUnitVectors(V(0, 1, 0), tg); g.add(m); }
  g.userData = { curve, U: axonU, L }; return g;
}
// --- bokeh dust + floating particles for depth
export function dust(scene, { n = 900, spread = 60, col = 0x9fd8ff, size = .12, op = .55 } = {}) {
  reseed(n); const p = []; for (let i = 0; i < n; i++) p.push((rnd() - .5) * spread, (rnd() - .5) * spread, (rnd() - .5) * spread);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
  const o = new THREE.Points(g, new THREE.PointsMaterial({ color: col, size, map: GLOW, transparent: true, opacity: op, depthWrite: false, blending: THREE.AdditiveBlending })); scene.add(o); return o;
}
export function lights(scene, { key = 0xffffff, rimA = 0x40c0ff, rimB = 0xff60c0, k = 3 } = {}) {
  scene.add(new THREE.HemisphereLight(0x9fd8ff, 0x200818, 1.2)); const a = new THREE.DirectionalLight(key, k); a.position.set(6, 9, 8); scene.add(a);
  const b = new THREE.DirectionalLight(rimA, 3.5); b.position.set(-8, 2, -9); scene.add(b); const c = new THREE.DirectionalLight(rimB, 2); c.position.set(9, -3, -6); scene.add(c);
}
export { smooth, clamp };
// --- x-ray window: cut a glowing see-through tunnel (toward the camera) into a surface group, centred on a world point
export function xrayWindow(group, { radius = 1.2, rimCol = 0xffd27a } = {}) {
  const U = { xc: { value: new THREE.Vector3() }, xr: { value: radius }, xon: { value: 0 }, xrim: { value: new THREE.Color(rimCol) } };
  group.traverse(o => { if (!o.material) return; const prev = o.material.onBeforeCompile; o.material.onBeforeCompile = (sh, r) => { prev && prev(sh, r);
    Object.assign(sh.uniforms, U);
    sh.fragmentShader = "uniform vec3 xc; uniform float xr,xon; uniform vec3 xrim;\n" + sh.fragmentShader.replace("#include <clipping_planes_fragment>",
      "#include <clipping_planes_fragment>\n vec3 xrVp=-vViewPosition; float xrD=length(xrVp.xy/(-xrVp.z)-xc.xy/(-xc.z))*(-xc.z); float xrF=step(xc.z-.3,xrVp.z);\n if(xon>.5 && xrD<xr && xrF>.5) discard;")
      .replace("#include <opaque_fragment>", "float xrE=(xon>.5)?smoothstep(xr+.25,xr,xrD)*xrF:0.; outgoingLight+=xrim*xrE*.55;\n#include <opaque_fragment>"); };
    o.material.needsUpdate = true; });
  return { U, update(cam, worldPoint, on = 1) { U.xc.value.copy(worldPoint).applyMatrix4(cam.matrixWorldInverse); U.xon.value = on; } };
}
