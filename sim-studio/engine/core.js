// Studio engine v2: renderer + cinematic post (bloom, depth of field, grade, vignette, grain),
// shot timeline with eased camera keyframes, and helpers shared by every episode.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { BokehPass } from "three/addons/postprocessing/BokehPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";

export const W = 1080, H = 1920;
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const ease = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;   // easeInOutCubic
export const easeOut = x => 1 - Math.pow(1 - clamp(x), 3);
export const lerp = (a, b, k) => a + (b - a) * k;
export const lerpV = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
let _seed = 7;
export const rnd = () => ((_seed = (_seed * 16807) % 2147483647) / 2147483647);
export const reseed = s => { _seed = s; };

// final look: lift/gamma grade, vignette, film grain, optional flash + chromatic aberration
const GradeShader = {
  uniforms: { tDiffuse: { value: null }, time: { value: 0 }, vignette: { value: .35 }, grain: { value: .045 },
    flash: { value: 0 }, ca: { value: 0 }, tint: { value: new THREE.Vector3(1, 1, 1) } },
  vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform float time,vignette,grain,flash,ca; uniform vec3 tint; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233))+time*7.)*43758.5453); }
    void main(){
      vec2 d=vUv-.5; vec3 c;
      if(ca>0.){ c.r=texture2D(tDiffuse,vUv+d*ca*.02).r; c.g=texture2D(tDiffuse,vUv).g; c.b=texture2D(tDiffuse,vUv-d*ca*.02).b; }
      else c=texture2D(tDiffuse,vUv).rgb;
      c*=tint;
      c*=1.-vignette*smoothstep(.25,.85,length(d*vec2(1.,.75)));
      c+= (h(vUv*1000.)-.5)*grain;
      c=mix(c,vec3(1.),flash);
      gl_FragColor=vec4(c,1.);
    }`
};

export function createStage(container) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(W, H); renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  container.appendChild(renderer.domElement);
  const camera = new THREE.PerspectiveCamera(40, W / H, .01, 2000);
  const composer = new EffectComposer(renderer);
  const renderPass = new RenderPass(new THREE.Scene(), camera); composer.addPass(renderPass);
  // Scrub NaN/Inf before blur passes. On D3D11 (ANGLE) a NaN from a shader (e.g. pow of a negative base) turns
  // into a solid black rectangle once bloom/bokeh blur it through their mip levels. max() returns the
  // non-NaN operand on D3D hardware, so clamp maps NaN to 0 and caps Inf.
  const Scrub = () => new ShaderPass({ uniforms: { tDiffuse: { value: null } },
    vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv; void main(){ vec4 c=texture2D(tDiffuse,vUv);
      bvec4 ok=greaterThanEqual(c,vec4(-1e9)); c=vec4(ok.x?c.x:0.,ok.y?c.y:0.,ok.z?c.z:0.,ok.w?c.w:1.); gl_FragColor=clamp(c,0.,64.); }` });
  composer.addPass(Scrub());
  const bokeh = new BokehPass(renderPass.scene, camera, { focus: 4, aperture: .0015, maxblur: .006 }); composer.addPass(bokeh); composer.addPass(Scrub());
  const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), .6, .5, .85); composer.addPass(bloom);
  const out = new OutputPass(); composer.addPass(out);
  const grade = new ShaderPass(GradeShader); composer.addPass(grade);
  return {
    renderer, camera, composer, bloom, bokeh, grade,
    render(scene, t, look = {}) {
      renderPass.scene = scene; bokeh.scene = scene;
      bokeh.enabled = look.dof !== false;
      bokeh.uniforms.focus.value = look.focus ?? 4; bokeh.uniforms.aperture.value = look.aperture ?? .0015; bokeh.uniforms.maxblur.value = look.maxblur ?? .006;
      bloom.strength = look.bloom ?? .6; bloom.threshold = look.bloomThreshold ?? .85; bloom.radius = look.bloomRadius ?? .5;
      renderer.toneMappingExposure = look.exposure ?? 1;
      const g = grade.uniforms; g.time.value = t; g.vignette.value = look.vignette ?? .35; g.grain.value = look.grain ?? .045;
      g.flash.value = look.flash ?? 0; g.ca.value = look.ca ?? 0; g.tint.value.set(...(look.tint ?? [1, 1, 1]));
      composer.render();
    }
  };
}

// camera path: keys = [{t, pos:[x,y,z], look:[x,y,z], fov}], eased between keys; t is shot-local seconds
export function cameraAt(keys, t, cam, shake = 0, time = 0) {
  let a = keys[0], b = keys[keys.length - 1];
  for (let i = 0; i < keys.length - 1; i++) if (t >= keys[i].t && t <= keys[i + 1].t) { a = keys[i]; b = keys[i + 1]; break; }
  if (t < keys[0].t) b = a;
  const k = a === b ? (t >= b.t ? 1 : 0) : (b.ease || ease)((t - a.t) / (b.t - a.t));
  const p = lerpV(a.pos, b.pos, k), l = lerpV(a.look, b.look, k);
  if (shake) { p[0] += Math.sin(time * 13.1) * shake; p[1] += Math.sin(time * 17.3) * shake * .7; }
  cam.position.set(...p); cam.lookAt(...l); cam.fov = lerp(a.fov ?? 40, b.fov ?? a.fov ?? 40, k); cam.updateProjectionMatrix();
  return cam.position.distanceTo(new THREE.Vector3(...l));
}

export function std(color, o = {}) { return new THREE.MeshStandardMaterial({ color, roughness: .75, metalness: 0, ...o }); }
export function addTo(parent, mesh, { cast = true, receive = true } = {}) { mesh.castShadow = cast; mesh.receiveShadow = receive; parent.add(mesh); return mesh; }

export function glowTexture() {
  const c = document.createElement("canvas"); c.width = c.height = 256; const g = c.getContext("2d");
  const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(.25, "rgba(255,255,255,.5)"); gr.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = gr; g.fillRect(0, 0, 256, 256); return new THREE.CanvasTexture(c);
}

// holographic panel: canvas-drawn text/graphics on an additive plane with scanlines
export function holoPanel({ w = 1.6, h = .5, px = 640, draw }) {
  const c = document.createElement("canvas"); c.width = px; c.height = Math.round(px * h / w);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { map: { value: tex }, time: { value: 0 }, opacity: { value: 1 }, color: { value: new THREE.Color(0x7fe3ff) } },
    vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: `uniform sampler2D map; uniform float time,opacity; uniform vec3 color; varying vec2 vUv;
      void main(){ vec4 t=texture2D(map,vUv); float scan=.82+.18*sin(vUv.y*300.-time*6.);
        float edge=smoothstep(0.,.02,vUv.x)*smoothstep(0.,.02,1.-vUv.x)*smoothstep(0.,.04,vUv.y)*smoothstep(0.,.04,1.-vUv.y);
        vec3 col=color*(.10*edge)+t.rgb*t.a*1.6; gl_FragColor=vec4(col*scan*opacity,1.); }`
  });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
  const g = c.getContext("2d");
  mesh.userData.redraw = (...args) => { g.clearRect(0, 0, c.width, c.height); draw(g, c.width, c.height, ...args); tex.needsUpdate = true; };
  mesh.userData.redraw(0);
  return mesh;
}
export function holoText(g, W, H, lines) {   // lines: [{text, size, color, y}]
  g.strokeStyle = "rgba(127,227,255,.9)"; g.lineWidth = 4; g.strokeRect(6, 6, W - 12, H - 12);
  for (const L of lines) { g.font = `800 ${L.size}px Bricolage, Inter, sans-serif`; g.fillStyle = L.color || "#dff8ff"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(L.text, W / 2, L.y * H); }
}
