// "Sim": the studio's recurring character. 1 unit tall, feet at origin, facing +z.
// API: sim.expr({brows, blink, mouth, look:[x,y]}) · sim.pose({armL, armR, head, legs, lean})
import * as THREE from "three";
import { std, addTo } from "./core.js";

export const SIM_COLORS = { skin: 0xe2a882, hoodie: 0xff7438, hoodieDark: 0xd95a24, pants: 0x27385e, shoe: 0xf4f4f2, sole: 0x2a2a2a, hair: 0x2b1b12, iris: 0x3a2a1c };

export function createSim() {
  const C = SIM_COLORS;
  const skin = std(C.skin, { roughness: .6 }), hoodie = std(C.hoodie, { roughness: .9 }), hoodieD = std(C.hoodieDark, { roughness: .9 });
  const pants = std(C.pants, { roughness: .85 }), shoe = std(C.shoe, { roughness: .5 }), sole = std(C.sole), hairM = std(C.hair, { roughness: .7 });
  const white = std(0xffffff, { roughness: .25 }), irisM = std(C.iris, { roughness: .3 }), black = std(0x0b0b0b, { roughness: .2 });
  const root = new THREE.Group(); const body = new THREE.Group(); root.add(body);
  const cap = (r, l, m, parent = body) => addTo(parent, new THREE.Mesh(new THREE.CapsuleGeometry(r, l, 10, 20), m));

  // legs with knees
  const legs = [];
  for (const sx of [-1, 1]) {
    const hip = new THREE.Group(); hip.position.set(sx * .068, .44, 0); body.add(hip);
    const thigh = cap(.058, .16, pants, hip); thigh.position.y = -.1;
    const knee = new THREE.Group(); knee.position.y = -.2; hip.add(knee);
    const shin = cap(.052, .15, pants, knee); shin.position.y = -.1;
    const foot = new THREE.Group(); foot.position.y = -.2; knee.add(foot);
    const s = addTo(foot, new THREE.Mesh(new THREE.CapsuleGeometry(.05, .09, 6, 12), shoe)); s.rotation.x = Math.PI / 2; s.position.set(0, -.005, .035); s.scale.set(1.05, 1, .8);
    const so = addTo(foot, new THREE.Mesh(new THREE.BoxGeometry(.1, .018, .2), sole)); so.position.set(0, -.045, .035);
    legs.push({ hip, knee, foot });
  }
  // torso (hoodie) with hood + pocket + strings
  const torso = new THREE.Group(); torso.position.y = .44; body.add(torso);
  const chest = cap(.135, .17, hoodie, torso); chest.position.y = .17; chest.scale.set(1, 1, .82);
  const hem = addTo(torso, new THREE.Mesh(new THREE.TorusGeometry(.128, .022, 8, 28), hoodieD)); hem.rotation.x = Math.PI / 2; hem.position.y = .02; hem.scale.set(1, .82, 1);
  const pocket = addTo(torso, new THREE.Mesh(new THREE.BoxGeometry(.16, .07, .02), hoodieD)); pocket.position.set(0, .09, .112);
  const hood = addTo(torso, new THREE.Mesh(new THREE.TorusGeometry(.085, .035, 10, 24), hoodieD)); hood.rotation.x = Math.PI / 2 - .35; hood.position.set(0, .345, -.03);
  for (const sx of [-1, 1]) { const st = addTo(torso, new THREE.Mesh(new THREE.CylinderGeometry(.006, .006, .09, 6), std(0xffffff))); st.position.set(sx * .03, .27, .118); }
  // arms with elbows
  const arms = [];
  for (const sx of [-1, 1]) {
    const sh = new THREE.Group(); sh.position.set(sx * .15, .31, 0); torso.add(sh);
    const joint = addTo(sh, new THREE.Mesh(new THREE.SphereGeometry(.058, 16, 12), hoodie)); joint.position.y = -.01;
    const up = cap(.045, .12, hoodie, sh); up.position.y = -.08;
    const el = new THREE.Group(); el.position.y = -.17; sh.add(el);
    const fo = cap(.041, .11, hoodie, el); fo.position.y = -.07;
    const cuff = addTo(el, new THREE.Mesh(new THREE.TorusGeometry(.036, .012, 6, 16), hoodieD)); cuff.rotation.x = Math.PI / 2; cuff.position.y = -.14;
    const hand = addTo(el, new THREE.Mesh(new THREE.SphereGeometry(.046, 16, 12), skin)); hand.position.y = -.185; hand.scale.set(.85, 1.05, .75);
    const thumb = addTo(el, new THREE.Mesh(new THREE.CapsuleGeometry(.014, .025, 4, 8), skin)); thumb.position.set(-sx * .03, -.17, .03); thumb.rotation.z = sx * .6;
    arms.push({ sh, el });
  }
  // neck + head
  const neckG = new THREE.Group(); neckG.position.y = .79; body.add(neckG);
  cap(.04, .04, skin, neckG).position.y = .02;
  const head = new THREE.Group(); head.position.y = .1; neckG.add(head);
  const skull = addTo(head, new THREE.Mesh(new THREE.SphereGeometry(.118, 32, 24), skin)); skull.scale.set(1, 1.04, .98);
  const cheekL = addTo(head, new THREE.Mesh(new THREE.SphereGeometry(.03, 12, 10), std(0xf0a58e, { roughness: .7, transparent: true, opacity: .55 })), { cast: false }); cheekL.position.set(-.07, -.03, .085);
  const cheekR = cheekL.clone(); cheekR.position.x = .07; head.add(cheekR);
  for (const sx of [-1, 1]) { const ear = addTo(head, new THREE.Mesh(new THREE.SphereGeometry(.03, 12, 10), skin)); ear.position.set(sx * .117, 0, 0); ear.scale.set(.5, 1, .8); }
  const nose = addTo(head, new THREE.Mesh(new THREE.SphereGeometry(.016, 12, 10), skin)); nose.position.set(0, -.012, .118);
  // hair: swept cap + fringe clumps
  const hairCap = addTo(head, new THREE.Mesh(new THREE.SphereGeometry(.125, 32, 20, 0, Math.PI * 2, 0, Math.PI * .5), hairM)); hairCap.position.set(0, .012, -.006); hairCap.rotation.x = -.18;
  [[-.06, .095, .066, .042, .4], [-.015, .108, .078, .046, .1], [.035, .104, .074, .044, -.3], [.075, .08, .056, .038, -.6], [-.092, .058, .036, .033, .7]].forEach(([x, y, z, r, rz]) => {
    const c = addTo(head, new THREE.Mesh(new THREE.SphereGeometry(r, 14, 10), hairM)); c.position.set(x, y, z); c.scale.set(1.2, .7, .9); c.rotation.z = rz; });
  // eyes: sclera, iris, pupil, highlight, eyelids
  const eyes = [];
  for (const sx of [-1, 1]) {
    const eg = new THREE.Group(); eg.position.set(sx * .044, .012, .095); head.add(eg);
    const sc = addTo(eg, new THREE.Mesh(new THREE.SphereGeometry(.031, 20, 16), white), { cast: false }); sc.scale.set(.9, 1.1, .6);
    const look = new THREE.Group(); eg.add(look);
    const ir = addTo(look, new THREE.Mesh(new THREE.CircleGeometry(.019, 24), irisM), { cast: false }); ir.position.z = .0185;
    const pu = addTo(look, new THREE.Mesh(new THREE.CircleGeometry(.0105, 20), black), { cast: false }); pu.position.z = .019;
    const hl = addTo(look, new THREE.Mesh(new THREE.CircleGeometry(.0055, 12), new THREE.MeshBasicMaterial({ color: 0xffffff })), { cast: false }); hl.position.set(.006, .007, .0195);
    const lid = addTo(eg, new THREE.Mesh(new THREE.SphereGeometry(.034, 20, 12, 0, Math.PI * 2, 0, Math.PI * .5), skin), { cast: false }); lid.scale.set(.95, 1.15, .7);
    const brow = addTo(head, new THREE.Mesh(new THREE.CapsuleGeometry(.007, .035, 4, 8), hairM), { cast: false });
    brow.rotation.z = Math.PI / 2; brow.position.set(sx * .046, .05, .113);
    eyes.push({ eg, look, lid, brow, sx });
  }
  // mouths (one visible at a time)
  const mouthM = std(0x5a1f1f, { roughness: .5 }), lipM = std(0xb8615a, { roughness: .5 });
  const mouths = {
    neutral: addTo(head, new THREE.Mesh(new THREE.CapsuleGeometry(.006, .03, 4, 8), lipM), { cast: false }),
    smile: addTo(head, new THREE.Mesh(new THREE.TorusGeometry(.028, .0065, 6, 20, Math.PI), lipM), { cast: false }),
    o: addTo(head, new THREE.Mesh(new THREE.SphereGeometry(.02, 16, 12), mouthM), { cast: false }),
    grin: addTo(head, new THREE.Mesh(new THREE.SphereGeometry(.035, 20, 12, 0, Math.PI * 2, Math.PI * .5, Math.PI * .5), mouthM), { cast: false }),
    flat: addTo(head, new THREE.Mesh(new THREE.CapsuleGeometry(.005, .04, 4, 8), lipM), { cast: false }),
  };
  mouths.neutral.rotation.z = mouths.flat.rotation.z = Math.PI / 2;
  mouths.smile.rotation.z = Math.PI; mouths.o.scale.set(.9, 1.2, .5); mouths.grin.scale.set(1, .7, .4);
  Object.values(mouths).forEach(m => m.position.set(0, -.052, .112));
  mouths.smile.position.y = -.04;

  const sim = {
    root, body, head, torso, legs, arms, eyes, mouths, neck: neckG,
    expr({ brows = 0, blink = 0, mouth = "neutral", look = [0, 0], mouthOpen = 1 } = {}) {
      for (const e of eyes) {
        e.lid.rotation.x = -1.2 + blink * 1.35;                   // lid rolls down
        e.lid.position.y = .012 - .001;
        e.look.position.set(look[0] * .008, look[1] * .008, 0);
        e.brow.position.y = .05 + brows * .014;
        e.brow.rotation.z = Math.PI / 2 + e.sx * (-brows * .25);
      }
      for (const k in mouths) mouths[k].visible = k === mouth;
      if (mouth === "o") mouths.o.scale.set(.9, 1.2 * mouthOpen, .5);
    },
    // angles in radians; arm: [raise (z), forward (x), elbow]; leg: [hip x, knee x]
    pose({ armL = [.15, 0, .1], armR = [.15, 0, .1], head: hd = [0, 0, 0], legL = [0, 0], legR = [0, 0], lean = 0, twist = 0 } = {}) {
      const [aL, aR] = arms;
      aL.sh.rotation.set(armL[1], 0, -armL[0]); aL.el.rotation.x = -armL[2];
      aR.sh.rotation.set(armR[1], 0, armR[0]); aR.el.rotation.x = -armR[2];
      head.rotation.set(hd[0], hd[1], hd[2]);
      legs[0].hip.rotation.x = legL[0]; legs[0].knee.rotation.x = legL[1];
      legs[1].hip.rotation.x = legR[0]; legs[1].knee.rotation.x = legR[1];
      body.rotation.x = lean; torso.rotation.y = twist;
    }
  };
  sim.expr(); sim.pose();
  return sim;
}

// natural blink track: returns 0..1 for time t
export function blinkAt(t, seed = 0) {
  const period = 3.1 + (seed % 3) * .7; const ph = (t + seed * 1.3) % period;
  return ph < .12 ? Math.sin(ph / .12 * Math.PI) : 0;
}
