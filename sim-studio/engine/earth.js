// Earth materials: procedural planet surface, and layered cut faces (crust/mantle/outer core/inner core).
import * as THREE from "three";

const NOISE = `
float h3(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n3(p);p*=2.03;a*=.5;}return s;}`;
export { NOISE };

export function earthSurfaceMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { lightDir: { value: new THREE.Vector3(-.6, .5, .8).normalize() } },
    vertexShader: `varying vec3 vN; varying vec3 vP; void main(){ vN=normalize(normalMatrix*normal); vP=normalize(position); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: `uniform vec3 lightDir; varying vec3 vN; varying vec3 vP; ${NOISE}
      void main(){ float c=fbm(vP*2.2+vec3(1.3,0.,4.1)); float land=smoothstep(.5,.53,c);
        float ice=smoothstep(.86,.92,abs(vP.y));
        vec3 ocean=mix(vec3(.04,.2,.45),vec3(.08,.36,.62),fbm(vP*6.));
        vec3 grass=mix(vec3(.28,.52,.22),vec3(.58,.52,.32),fbm(vP*9.)*.9);
        vec3 col=mix(ocean,grass,land); col=mix(col,vec3(.93,.96,1.),ice);
        float cl=smoothstep(.55,.75,fbm(vP*5.+vec3(7.)))*.5; col=mix(col,vec3(1.),cl);
        vec3 L=normalize((viewMatrix*vec4(lightDir,0.)).xyz); float d=max(dot(vN,L),0.);
        col*=.22+.95*d; float rim=pow(1.-max(dot(vN,vec3(0,0,1)),0.),3.); col+=vec3(.3,.55,1.)*rim*.7;
        gl_FragColor=vec4(col,1.);
        #include <colorspace_fragment>
      }`
  });
}

// radius fractions (real Earth): inner core 1220 km, outer core 3480 km, crust ~35 km
export const LAYERS = { inner: 1220 / 6371, outer: 3480 / 6371, crust: 1 - 35 / 6371 };

export function cutFaceMaterial(R) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { R: { value: R }, time: { value: 0 }, glow: { value: 1 } },
    vertexShader: `varying vec3 vL; void main(){ vL=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: `uniform float R,time,glow; varying vec3 vL; ${NOISE}
      void main(){ float r=length(vL)/R; vec3 p=vL/R*6.;
        vec3 col;
        if(r<${LAYERS.inner.toFixed(4)}){ col=mix(vec3(1.,.95,.75),vec3(1.,.82,.45),fbm(p*3.+time*.2))*1.25*glow; }
        else if(r<${LAYERS.outer.toFixed(4)}){ float f=fbm(p*2.+vec3(0.,time*.3,0.)); col=mix(vec3(1.,.45,.08),vec3(1.,.75,.3),f)*(.85+.3*f)*glow; }
        else if(r<${LAYERS.crust.toFixed(4)}){ float k=(r-${LAYERS.outer.toFixed(4)})/(${(LAYERS.crust - LAYERS.outer).toFixed(4)});
          float f=fbm(p*1.6+vec3(time*.05)); col=mix(vec3(1.,.38,.08)*1.1,vec3(.42,.12,.05),k)*(.55+.35*f)*mix(1.,.6,k)*glow; }
        else { col=vec3(.45,.33,.22); }
        // thin dark lines at layer boundaries
        float b=min(min(abs(r-${LAYERS.inner.toFixed(4)}),abs(r-${LAYERS.outer.toFixed(4)})),abs(r-${LAYERS.crust.toFixed(4)}));
        col*=mix(.55,1.,smoothstep(.0,.006,b));
        gl_FragColor=vec4(col,1.);
        #include <colorspace_fragment>
      }`
  });
}

// Earth with a quarter wedge removed (wedge where x<0, z>0) so the layers show.
export function cutawayEarth(R) {
  const g = new THREE.Group();
  const shell = new THREE.Mesh(new THREE.SphereGeometry(R, 128, 96, Math.PI / 2, Math.PI * 1.5), earthSurfaceMaterial()); g.add(shell);
  const faceMat = cutFaceMaterial(R);
  const f1 = new THREE.Mesh(new THREE.CircleGeometry(R * .999, 128, Math.PI / 2, Math.PI), faceMat); g.add(f1);          // plane z=0, x<0
  const f2 = new THREE.Mesh(new THREE.CircleGeometry(R * .999, 128, -Math.PI / 2, Math.PI), faceMat); f2.rotation.y = -Math.PI / 2; g.add(f2); // plane x=0, z>0
  const atmo = new THREE.Mesh(new THREE.SphereGeometry(R * 1.04, 96, 64), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.BackSide,
    vertexShader: `varying vec3 vN;void main(){vN=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader: `varying vec3 vN;void main(){float i=pow(max(.72-dot(vN,vec3(0,0,1)),0.),3.);gl_FragColor=vec4(.35,.6,1.,1.)*clamp(i,0.,1.);}` }));
  g.add(atmo);
  g.userData.faceMat = faceMat;
  return g;
}
