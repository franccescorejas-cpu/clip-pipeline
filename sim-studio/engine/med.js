// Med engine: building blocks for procedure/device videos in the warm "inside the body" look.
// pinkBody (milky glass mannequin), heart (4 chambers + conduction system), leadTube (catheter/wire that grows along a curve),
// device (cutaway pulse generator), ecg (trace drawn on a 2D canvas), plus beat timing helpers.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { pharmaMat, GLOW, V } from "/engine/bio.js";
import { smooth, clamp } from "/engine/core.js";

export const BEAT = 1.35;   // one heartbeat spans f = 0..1.35 (f is "phase units": atria .0-.28, AV delay .28-.5, ventricles .5-1.2)
const sprite = (col, s, op = 1) => { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color: col, transparent: true, opacity: op, blending: THREE.AdditiveBlending, depthWrite: false })); m.scale.setScalar(s); return m; };
const bump = (f, a, b) => Math.sin(Math.PI * clamp((f - a) / (b - a)));

// --- milky glass mannequin (additive fresnel shell so organs show through)
export function pinkBody(s, { col = [1, .72, .8], op = 1 } = {}) {
  const g = new THREE.Group(); const U = { op: { value: op } };
  const mat = new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    vertexShader: `varying vec3 vN; varying vec3 vV; void main(){ vec4 mv=modelViewMatrix*vec4(position,1.); vV=-mv.xyz; vN=normalMatrix*normal; gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `uniform float op; varying vec3 vN; varying vec3 vV; void main(){ float fr=pow(max(1.-abs(dot(normalize(vN),normalize(vV))),0.),2.2); gl_FragColor=vec4(vec3(${col.join(",")})*(.05+fr*.75)*op,1.); }` });
  const part = (geo, p, r = [0, 0, 0]) => { const m = new THREE.Mesh(geo, mat); m.position.set(...p); m.rotation.set(...r); g.add(m); };
  part(new THREE.SphereGeometry(.13, 48, 32), [0, 1.66, 0]); part(new THREE.CapsuleGeometry(.05, .08, 8, 24), [0, 1.5, 0]);
  const torso = new THREE.CapsuleGeometry(.17, .42, 12, 40); torso.scale(1.25, 1, .72); part(torso, [0, 1.17, 0]);
  for (const sd of [1, -1]) { part(new THREE.SphereGeometry(.06, 24, 16), [sd * .26, 1.4, 0]); part(new THREE.CapsuleGeometry(.05, .3, 8, 24), [sd * .27, 1.24, 0], [0, 0, sd * .12]); part(new THREE.CapsuleGeometry(.042, .28, 8, 24), [sd * .31, .93, .03], [-.1, 0, sd * .05]);
    part(new THREE.CapsuleGeometry(.075, .4, 8, 24), [sd * .1, .62, 0]); part(new THREE.CapsuleGeometry(.055, .38, 8, 24), [sd * .1, .2, 0]); }
  s.add(g); return { g, U };
}

// --- heart: local height ~1.4, RA top-left (patient's right), apex bottom-right. Add to a scene and scale it.
export function heart() {
  const g = new THREE.Group(), body = new THREE.Group(); g.add(body);
  const mk = (col, op = .72) => { const m = pharmaMat(col, { rim: .9, rough: .28, clear: .8, emissive: 0, emissiveCol: 0xffa030 }); m.transparent = true; m.opacity = op; m.depthWrite = false; m.side = THREE.DoubleSide; return m; };
  const ch = {}; const ell = (name, c, r, rz, col) => { const geo = new THREE.SphereGeometry(1, 64, 48), pa = geo.attributes.position, vent = name === "lv" || name === "rv";
    for (let i = 0; i < pa.count; i++) { const x = pa.getX(i), y = pa.getY(i), z = pa.getZ(i), t = clamp(-y), tp = vent ? 1 - .55 * t * t : 1, d = 1 + .045 * Math.sin(x * 5 + y * 3 + name.length) * Math.sin(z * 4 + y * 2); pa.setXYZ(i, x * tp * d, y * d, z * tp * d); } geo.computeVertexNormals();
    const m = new THREE.Mesh(geo, mk(col)); m.position.set(...c); m.scale.set(...r); m.rotation.z = rz; m.userData.base = m.scale.clone(); body.add(m); ch[name] = m; };
  ell("rv", [-.14, -.14, .1], [.22, .36, .2], .18, 0xd9505a); ell("lv", [.17, -.18, -.02], [.25, .42, .23], -.28, 0xc9404f);
  ell("ra", [-.3, .2, .02], [.17, .21, .16], 0, 0xe0646c); ell("la", [.1, .3, -.12], [.19, .15, .16], 0, 0xd4565f);
  const tube = (pts, r, col, op = .8) => { const t = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => V(...p))), 48, r, 16), mk(col, op)); body.add(t); return t; };
  tube([[.1, .18, 0], [.06, .5, 0], [.16, .68, 0], [.34, .6, 0], [.38, .3, -.02]], .065, 0xd04040); tube([[-.3, .35, .02], [-.3, .85, .02]], .06, 0x7088dd); tube([[-.3, .05, .02], [-.3, -.45, .0]], .06, 0x7088dd);
  tube([[-.05, .2, .15], [-.02, .5, .2], [.15, .62, .12]], .055, 0x7088dd, .75);
  const P = { sa: V(-.31, .33, .12), av: V(-.08, .05, .12), his: V(-.03, -.08, .12), tip: V(-.17, -.36, .1) };
  const cA1 = new THREE.CatmullRomCurve3([P.sa, V(-.26, .2, .13), P.av]), cA2 = new THREE.CatmullRomCurve3([P.sa, V(-.1, .42, .1), V(.04, .42, .06), V(.14, .34, .0)]);
  const cL = new THREE.CatmullRomCurve3([P.av, P.his, V(.1, -.25, .1), V(.2, -.45, .05)]), cR = new THREE.CatmullRomCurve3([P.av, P.his, V(-.1, -.25, .12), P.tip]);
  const mkS = (col, sz) => { const s = sprite(col, sz, 0); body.add(s); return s; };
  const sSA = mkS(0xffe08a, .2), sAV = mkS(0xffe08a, .17), sA1 = mkS(0xfff0b0, .12), sA2 = mkS(0xfff0b0, .12), sV1 = mkS(0xfff0b0, .12), sV2 = mkS(0xfff0b0, .12), sPulse = mkS(0x9fe8ff, .2);
  for (const k of ["sa", "av"]) { const n = new THREE.Mesh(new THREE.SphereGeometry(.022, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffd070 })); n.position.copy(P[k]); body.add(n); }
  const show = (s, p, o = 1) => { s.position.copy(p); s.material.opacity = o; };
  const api = { g, body, ch, P, curves: { cA1, cA2, cL, cR },
    world: (p) => { g.updateMatrixWorld(true); return g.localToWorld(p.clone()); },
    // f: phase in BEAT units (or null = rest). mode: normal | blocked | paced
    update(f, mode = "normal") {
      for (const s of [sSA, sAV, sA1, sA2, sV1, sV2, sPulse]) s.material.opacity = 0;
      let atr = 0, ven = 0, sqA = 0, sqV = 0; sAV.material.color.set(0xffe08a);
      if (f !== null && f >= 0 && f < BEAT + .2) {
        if (mode === "normal" || mode === "blocked") {
          show(sSA, P.sa, bump(f, 0, .3) * .9); atr = smooth(0, .12, f) * (1 - smooth(.3, .5, f)); sqA = bump(f, .1, .32);
          if (f < .3) { show(sA1, cA1.getPoint(clamp(f / .26)), 1); show(sA2, cA2.getPoint(clamp(f / .26)), 1); }
          const avOn = smooth(.24, .3, f) * (1 - smooth(.5, .56, f)); if (avOn > 0) show(sAV, P.av, avOn * (.75 + .25 * Math.sin(f * 70)));
          if (mode === "normal") { const p = clamp((f - .5) / .3); if (f > .5 && f < .84) { show(sV1, cL.getPoint(p), 1); show(sV2, cR.getPoint(p), 1); }
            ven = smooth(.55, .75, f) * (1 - smooth(.95, 1.25, f)); sqV = bump(f, .7, 1.05); }
          else { sAV.material.color.set(0xff3030); show(sAV, P.av, smooth(.24, .32, f) * (1 - smooth(.62, .85, f)) * (.7 + .3 * Math.sin(f * 90))); }
        } else if (mode === "paced") {   // pulse starts at the lead tip in the right ventricle and spreads up and across
          const p = clamp(f / .32); if (f < .4) show(sPulse, P.tip, (1 - smooth(.15, .4, f)) * 1.2);
          if (f < .4) { show(sV1, cR.getPoint(1 - p), 1); show(sV2, cL.getPoint(1 - p * .9), 1); }
          ven = smooth(.12, .35, f) * (1 - smooth(.8, 1.2, f)); sqV = bump(f, .28, .75);
        }
      }
      ch.ra.material.emissiveIntensity = ch.la.material.emissiveIntensity = atr * 1.1; ch.rv.material.emissiveIntensity = ch.lv.material.emissiveIntensity = ven * 1.25;
      for (const k of ["ra", "la"]) ch[k].scale.copy(ch[k].userData.base).multiplyScalar(1 - .1 * sqA);
      for (const k of ["rv", "lv"]) ch[k].scale.copy(ch[k].userData.base).multiplyScalar(1 - .12 * sqV);
    },
    flash(p, size, a) { show(sSA, p, a); sSA.scale.setScalar(size); }, sa: sSA, av: sAV, pulse: sPulse };
  return api;
}

// --- beat schedule: [{t, k:"n"|"p"|"b", spf}] ; spf = seconds per phase unit (slow motion = big spf)
export function beatAt(beats, now) { let b = null; for (const x of beats) if (x.t <= now && (b === null || x.t > b.t)) b = x; if (!b) return null; const f = (now - b.t) / b.spf; return f < BEAT + .3 ? { f, mode: b.k === "p" ? "paced" : b.k === "b" ? "blocked" : "normal" } : null; }

// --- lead (thin insulated wire) growing along a curve, with a screw-in helix tip
export function leadTube(curve, r = .006, col = 0xfff0b0) {
  const T = 220, R = 10; const geo = new THREE.TubeGeometry(curve, T, r, R, false); const mat = pharmaMat(col, { rim: .5, rough: .3, emissive: .35 }); const mesh = new THREE.Mesh(geo, mat);
  const tip = new THREE.Group(); const hp = []; for (let i = 0; i <= 40; i++) { const a = i / 40 * Math.PI * 2 * 3; hp.push(V(Math.cos(a) * r * 1.7, Math.sin(a) * r * 1.7, i / 40 * r * 8)); }
  tip.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(hp), 80, r * .38, 6), pharmaMat(0xd8dde8, { rim: .4, rough: .2, emissive: .15 })));
  const cap = new THREE.Mesh(new THREE.SphereGeometry(r * 1.9, 16, 12), pharmaMat(0xfff4c8, { rim: .5, emissive: .5 })); tip.add(cap); const glow = sprite(0xffe08a, r * 18, .0); tip.add(glow);
  const g = new THREE.Group(); g.add(mesh, tip);
  const api = { g, tip, glow, mesh, curve,
    set(grow, screw = 0) { grow = clamp(grow); geo.setDrawRange(0, Math.floor(T * grow) * R * 6); const p = curve.getPoint(grow), tg = curve.getTangent(grow);
      tip.position.copy(p).addScaledVector(tg, screw * r * 5); tip.quaternion.setFromUnitVectors(V(0, 0, 1), tg.clone().normalize()); tip.rotateZ(screw * 14); tip.visible = grow > .002; } };
  api.set(0); return api;
}

// --- pulse generator with cutaway: shell fades to show battery + computer board
export function device() {
  const g = new THREE.Group(); const sm = pharmaMat(0xe8edf5, { rim: .8, rough: .15, clear: 1 }); sm.metalness = .6; sm.transparent = true;
  const shell = new THREE.Mesh(new RoundedBoxGeometry(1.0, .8, .22, 6, .12), sm); g.add(shell);
  const hm = pharmaMat(0xffb040, { rim: .8, rough: .2, emissive: .15 }); hm.transparent = true; const header = new THREE.Mesh(new RoundedBoxGeometry(.3, .32, .2, 5, .06), hm); header.position.set(.34, .52, 0); g.add(header);
  const battery = new THREE.Mesh(new RoundedBoxGeometry(.52, .62, .1, 5, .05), pharmaMat(0xaeb8c8, { rim: .6, rough: .25, emissive: .1 })); battery.position.set(-.2, 0, 0); g.add(battery);
  const board = new THREE.Mesh(new THREE.BoxGeometry(.3, .62, .035), new THREE.MeshStandardMaterial({ color: 0x0f7a6e, emissive: 0x08403a, roughness: .5 })); board.position.set(.26, 0, 0); g.add(board);
  for (let i = 0; i < 6; i++) { const c = new THREE.Mesh(new THREE.BoxGeometry(.09, .07, .03), new THREE.MeshStandardMaterial({ color: 0x222a33, emissive: 0xffc040, emissiveIntensity: .6 })); c.position.set(.26 + (i % 2 ? .06 : -.06), -.22 + Math.floor(i / 2) * .2, .03); g.add(c); }
  return { g, shell, header, battery, board, open(a) { sm.opacity = 1 - .8 * a; hm.opacity = 1 - .7 * a; } };
}

// --- ECG on a 2D canvas. waveform in phase units f (P .14, Q .5, R .56, S .62, T .95). kinds: n normal, p paced (spike + wide QRS), b blocked (P only)
const gs = (x, m, w, a) => a * Math.exp(-(((x - m) / w) ** 2));
export function ecgValue(f, k) { if (f < 0 || f > BEAT) return 0; if (k === "b") return gs(f, .14, .06, .13); if (k === "p") return gs(f, .52, .045, .85) + gs(f, .62, .05, -.25) + gs(f, 1.0, .11, -.2);
  return gs(f, .14, .06, .13) + gs(f, .5, .012, -.14) + gs(f, .56, .02, 1) + gs(f, .62, .018, -.28) + gs(f, .95, .1, .26); }
export function ecg(ctx, beats, now, { x0 = 90, x1 = 990, y = 1580, h = 56, win = 3.2, col = "#9fffd0", alpha = 1 } = {}) {
  ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = "rgba(255,255,255,.12)"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x1, y); ctx.stroke();
  ctx.strokeStyle = col; ctx.lineWidth = 5; ctx.shadowColor = col; ctx.shadowBlur = 16; ctx.lineJoin = "round"; ctx.beginPath(); let started = false;
  for (let x = x0; x <= x1; x += 3) { const tau = now - (x1 - x) / (x1 - x0) * win; let b = null; for (const q of beats) if (q.t <= tau && (b === null || q.t > b.t)) b = q;
    const v = b ? ecgValue((tau - b.t) / b.spf, b.k) : 0; const yy = y - v * h; if (!started) { ctx.moveTo(x, yy); started = true; } else ctx.lineTo(x, yy); }
  ctx.stroke();
  for (const q of beats) if (q.k === "p") { const x = x1 - (now - (q.t + .44 * q.spf)) / win * (x1 - x0); if (x > x0 && x < x1) { ctx.strokeStyle = "#ffe08a"; ctx.shadowColor = "#ffe08a"; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x, y - h * 1.5); ctx.lineTo(x, y + h * .6); ctx.stroke(); } }
  ctx.restore();
}
