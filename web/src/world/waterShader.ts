import * as THREE from 'three';

export interface WaterUniforms {
  [uniform: string]: THREE.IUniform<unknown>;
  uLake: {value: THREE.Texture | null};
  uLakeVP: {value: THREE.Matrix4};
  uLakeWeight: {value: number};
  uTime: { value: number };
  uSunDir: { value: THREE.Vector3 };
  uSunColor: { value: THREE.Color };
  uSkyHorizon: { value: THREE.Color };
  uSkyZenith: { value: THREE.Color };
  uDeepColor: { value: THREE.Color };
  uShallowColor: { value: THREE.Color };
  uFogColor: { value: THREE.Color };
  uFogDensity: { value: number };
  uNight: { value: number };
}

// Shared linear HDR water for the lake and canals. The separate raised pools use sky only.
export function createWaterMaterial(): { material: THREE.ShaderMaterial; uniforms: WaterUniforms } {
  const uniforms: WaterUniforms = {
    ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights),
    uShore: {value:null},
    uLake: {value:null},
    uLakeVP: {value:new THREE.Matrix4()},
    uLakeWeight: {value:0},
    uTime: { value: 0 },
    uSunDir: { value: new THREE.Vector3(0.45, 0.75, 0.48).normalize() },
    uSunColor: { value: new THREE.Color('#fff2dc') },
    uSkyHorizon: { value: new THREE.Color('#c2daf0') },
    uSkyZenith: { value: new THREE.Color('#2a68b0') },
    uDeepColor: { value: new THREE.Color('#0d2426') },
    uShallowColor: { value: new THREE.Color('#1a3937') },
    uFogColor: { value: new THREE.Color('#c8dff0') },
    uFogDensity: { value: 0.00022 },
    uNight: { value: 0.0 },
  };

  const vertexShader = /* glsl */ `
    #include <common>
    #include <shadowmap_pars_vertex>

    varying vec3 vWorldPos;

    void main() {
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vec4 worldPosition = wp;
      vec3 transformedNormal = normalMatrix * normal;
      #include <shadowmap_vertex>
      vWorldPos = wp.xyz;

      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `;

  const fragmentShader = /* glsl */ `
    precision highp float;
    #include <common>
    #include <packing>
    #include <lights_pars_begin>
    #include <shadowmap_pars_fragment>
    #include <shadowmask_pars_fragment>
    uniform sampler2D uShore;
    uniform sampler2D uLake;
    uniform mat4 uLakeVP;
    uniform float uLakeWeight;

    varying vec3 vWorldPos;


    uniform float uTime;
    uniform vec3 uSunDir;
    uniform vec3 uSunColor;
    uniform vec3 uSkyHorizon;
    uniform vec3 uSkyZenith;
    uniform vec3 uDeepColor;
    uniform vec3 uShallowColor;
    uniform vec3 uFogColor;
    uniform float uFogDensity;
    uniform float uNight;

    float hash21(vec2 p) {
      p = fract(p * vec2(234.34, 435.345));
      p += dot(p, p + 34.23);
      return fract(p.x * p.y);
    }

    float vnoise(vec2 p) {
      vec2 i = floor(p);
      vec2 f = fract(p);
      vec2 u = f * f * (3.0 - 2.0 * f);
      float a = hash21(i);
      float b = hash21(i + vec2(1.0, 0.0));
      float c = hash21(i + vec2(0.0, 1.0));
      float d = hash21(i + vec2(1.0, 1.0));
      return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
    }

    // 3-layer rotated isotropic swell + capillary wind ripples (zero directional striping!)
    float waterHeight(vec2 p, float t, float detailFade) {
      mat2 rot1 = mat2(0.80, -0.60, 0.60, 0.80);
      mat2 rot2 = mat2(0.55, 0.83, -0.83, 0.55);
      // Low-frequency calm lake swell
      vec2 q1 = p * 0.11 + vec2(t * 0.14, -t * 0.10);
      float h = vnoise(q1) * 0.52;
      // Mid-frequency breeze ripples
      vec2 q2 = rot1 * (p * 0.29) + vec2(-t * 0.24, t * 0.19);
      h += vnoise(q2) * 0.28;
      // Fine capillary micro-glint (smoothly damped at distance to prevent shimmering)
      if (detailFade > 0.02) {
        vec2 q3 = rot2 * (p * 0.78) + vec2(t * 0.38, t * 0.31);
        float fine = vnoise(q3) * 0.14 + vnoise(rot1 * (p * 1.65) - vec2(t * 0.52, -t * 0.44)) * 0.06;
        h += fine * detailFade;
      }
      return h;
    }

    vec3 waterNormal(vec2 p, float t, float dist, float bankCalm) {
      float detailFade = 1.0 - smoothstep(45.0, 320.0, dist);
      float eps = 0.20 + dist * 0.0014;
      float hL = waterHeight(p - vec2(eps, 0.0), t, detailFade);
      float hR = waterHeight(p + vec2(eps, 0.0), t, detailFade);
      float hD = waterHeight(p - vec2(0.0, eps), t, detailFade);
      float hU = waterHeight(p + vec2(0.0, eps), t, detailFade);
      // Subtle physical micro-surface tilt damped near vertical granite banks & far away
      float strength = mix(0.21, 0.065, clamp(dist / 580.0, 0.0, 1.0)) * bankCalm;
      return normalize(vec3((hL - hR) * strength / eps, 1.0, (hD - hU) * strength / eps));
    }

    void main() {
      vec3 toCam = cameraPosition - vWorldPos;
      float dist = length(toCam);
      vec3 V = toCam / max(dist, 0.001);

      // Bank distance comes from the shoreline field in metres.
      float vBankDist = 6.*texture2D(uShore,vWorldPos.xz/1280.+.5).r;
      bool courtyard = vWorldPos.y > -.679; // Raised canals cannot use the lake reflection plane.
      float bankT = smoothstep(0.0, courtyard ? 1.15 : 2.65, max(vBankDist, 0.0));
      float bankCalm = mix(0.45, 1.0, smoothstep(0.0, 2.2, max(vBankDist, 0.0)));
      vec2 p = vWorldPos.xz;
      vec2 warp = vec2(vnoise(p*.022),vnoise(p*.019+12.6))-.5;
      float wind = smoothstep(.25,.78,vnoise(p*.015 + warp*.88 + uTime*vec2(.006,.002)));
      vec3 N = waterNormal(p+warp*3., uTime, dist, bankCalm*mix(.31,1.25,wind));
      float shade = getShadowMask();

      // True Physical Schlick Fresnel (water IOR = 1.333 => F0 = 0.02)
      float NdotV = clamp(dot(N, V), 0.001, 1.);
      float fresnel = 0.02 + 0.98 * pow(1.0 - NdotV, 5.0);

      // Sky dome reflection with subtle cloud-like tonal modulation
      vec3 R = reflect(-V, N);
      float skyElev = clamp(R.y * 1.45, 0.0, 1.0);
      vec3 skyRefl = mix(uSkyHorizon, uSkyZenith, pow(skyElev, 0.62));
      float cloudBreak = 0.92 + 0.08 * vnoise(vWorldPos.xz * 0.009 + vec2(uTime * 0.015, 0.0));
      skyRefl *= cloudBreak;

      // Subtle architectural shoreline darkening / bank ambient occlusion + stone bounce reflection near walls
      float bankAO = courtyard ? mix(.82,1.,bankT) : mix(.64,1.,smoothstep(0.,1.75,max(vBankDist,0.)));
      if(courtyard) bankT *= .72;
      float silt = vnoise(p*.012+warp*.6);
      float shallowMask = (1.-bankT)*(.25+.17*wind) + .24*silt;
      vec3 waterBody = mix(uDeepColor,uShallowColor,shallowMask);
      waterBody *= (.78 + .27*silt + .18*wind + .09*max(dot(N,uSunDir),0.));
      // The RT is linear, like the world pass. Keep the fallback at the same
      // exposure. Clamp UVs and crossfade at the reprojection boundary.
      vec4 clip = uLakeVP*vec4(vWorldPos,1.);
      vec2 uv = .5 + .5*clip.xy/max(.001,clip.w);
      vec2 bend = (viewMatrix*vec4(N.x,0.,N.z,0.)).xz;
      uv += bend*vec2(.086,.215)*mix(1.,.28,smoothstep(60.,320.,dist));
      vec2 edge = min(uv,1.-uv);
      float valid = smoothstep(0.,.045,min(edge.x,edge.y))*uLakeWeight;
      valid *= (1.-smoothstep(155.,240.,cameraPosition.y))*(1.-smoothstep(300.,620.,dist));
      vec3 reflected = texture2D(uLake,clamp(uv,.001,.999)).rgb;
      vec3 light = mix(skyRefl,reflected,courtyard?0.:valid);
      float weight = (.089 + .72*fresnel + .11*pow(1.-NdotV,2.)) * mix(.76,1.,bankT);
      vec3 col = mix(waterBody*mix(.58,1.,shade), light*vec3(.77,.86,.88),weight);
      col *= bankAO;

      // Crisp, natural sun/moon specular wavelets (never blowing out canals into white plastic!)
      vec3 H = normalize(uSunDir + V);
      float specTight = pow(max(dot(N, H), 0.0), 260.0) * (1.15 - uNight * 0.55);
      float specMid = pow(max(dot(N, H), 0.0), 54.0) * (0.09 - uNight * 0.04);
      float celestialVis = smoothstep(-0.04, 0.12, uSunDir.y);
      col += uSunColor * (specTight + specMid) * shade * celestialVis * mix(0.45, 1.0, bankT);

      // Soft penumbra of the shore walk and projecting observation deck.
      vec2 delta=vWorldPos.xz-vec2(-253.35,127.36);
      vec2 dock=vec2(dot(delta,vec2(.875,.484)),dot(delta,vec2(-.484,.875)));
      vec2 a=abs(dock-vec2(0.,.265))-vec2(14.25,1.335);
      vec2 b=abs(dock-vec2(5.75,3.35))-vec2(3.65,1.75);
      float deckDist=min(max(a.x,a.y),max(b.x,b.y));
      col*=mix(.46,1.,smoothstep(-.18,.85,deckDist));
      if(courtyard) col+=vec3(.013,.032,.017)*(.8+.2*bankT);

      // Atmospheric perspective matched to scene fog
      float fogFactor = (1.0 - exp(-pow(dist * uFogDensity, 2.0))) * 0.55;
      col = mix(col, uFogColor, clamp(fogFactor, 0.0, 0.70));

      gl_FragColor = vec4(col, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }
  `;

  const material = new THREE.ShaderMaterial({
    uniforms,
    lights: true,
    vertexShader,
    fragmentShader,
    transparent: false,
    depthWrite: true,
    depthTest: true,
  });

  return { material, uniforms };
}
