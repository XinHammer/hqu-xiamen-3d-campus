import * as THREE from 'three';
import type { TimeOfDay } from '../types';
import { nightGlowUniform, signageGlowUniform } from './surfaceDetail';

export type SkyTimeOfDay = TimeOfDay | 'golden';
import type { CampusMaterials } from './materials';
import type { WaterUniforms } from './waterShader';

interface LightingPreset {
  sunAzimuth: number;
  sunElevation: number;
  sunColor: THREE.Color;
  sunIntensity: number;
  hemiSky: THREE.Color;
  hemiGround: THREE.Color;
  hemiIntensity: number;
  skyZenith: THREE.Color;
  skyHorizon: THREE.Color;
  sunGlow: THREE.Color;
  fogColor: THREE.Color;
  fogDensity: number;
  waterDeep: THREE.Color;
  waterShallow: THREE.Color;
  exposure: number;
  nightFactor: number;
  windowGlow: number;
  signageGlow: number;
  goldenHaze: number;
  cloudTint: THREE.Color;
}

const PRESETS: Record<SkyTimeOfDay, LightingPreset> = {
  dawn: {
    sunAzimuth: 72,
    sunElevation: 15,
    sunColor: new THREE.Color('#ffd0a6'),
    sunIntensity: 2.34,
    hemiSky: new THREE.Color('#a6cef2'),
    hemiGround: new THREE.Color('#746a60'),
    hemiIntensity: 0.96,
    skyZenith: new THREE.Color('#2c5e94'),
    skyHorizon: new THREE.Color('#f4c49e'),
    sunGlow: new THREE.Color('#ffdeb8'),
    fogColor: new THREE.Color('#dfc6b4'),
    fogDensity: 0.00046,
    waterDeep: new THREE.Color('#394f51'),
    waterShallow: new THREE.Color('#666546'),
    exposure: 1.08,
    nightFactor: 0.2, windowGlow: .26, signageGlow: 0.15, goldenHaze: 0,
    cloudTint: new THREE.Color('#ffe2ca'),
  },
  day: {
    // V5 Default: Bright Xiamen sunny coastal light (SSE sun illuminating South Gate, 凤凰苑 dorm balconies, 683m corridor & Library cobalt glass!)
    sunAzimuth: 162,
    sunElevation: 44,
    sunColor: new THREE.Color('#fff9ef'),
    sunIntensity: 3.05,
    hemiSky: new THREE.Color('#b6ddff'),
    hemiGround: new THREE.Color('#7c8274'),
    hemiIntensity: 1.32,
    skyZenith: new THREE.Color('#2570be'),
    skyHorizon: new THREE.Color('#cbe2f5'),
    sunGlow: new THREE.Color('#fff9e6'),
    fogColor: new THREE.Color('#c8dff0'),
    fogDensity: 0.000245,
    waterDeep: new THREE.Color('#426964'),
    waterShallow: new THREE.Color('#828451'),
    exposure: 1.12,
    nightFactor: 0.0, windowGlow: .06, signageGlow: 0.0, goldenHaze: 0,
    cloudTint: new THREE.Color('#ffffff'),
  },
  golden: {
    sunAzimuth: 248,
    sunElevation: 15.5,
    sunColor: new THREE.Color('#ffc17c'),
    sunIntensity: 3.62,
    hemiSky: new THREE.Color('#7ea6dc'),
    hemiGround: new THREE.Color('#4a3f38'),
    hemiIntensity: 1.18,
    skyZenith: new THREE.Color('#244f8b'),
    skyHorizon: new THREE.Color('#f5c991'),
    sunGlow: new THREE.Color('#ffda90'),
    fogColor: new THREE.Color('#bbd3eb'),
    fogDensity: .00046,
    waterDeep: new THREE.Color('#2a4958'),
    waterShallow: new THREE.Color('#615f49'),
    exposure: 1.08,
    nightFactor: .36, windowGlow: .58, signageGlow: 0.45, goldenHaze: 1,
    cloudTint: new THREE.Color('#ffdbaf'),
  },
  sunset: {
    // Photographic Xiamen golden-hour coast (Default V4 look): warm amber-gold sun + crisp cobalt-apricot sky fill + subtle dusk windows!
    sunAzimuth: 252,
    sunElevation: 14.5,
    sunColor: new THREE.Color('#ffaf6b'),
    sunIntensity: 2.72,
    hemiSky: new THREE.Color('#b6a8d0'),
    hemiGround: new THREE.Color('#6f5e54'),
    hemiIntensity: 1.06,
    skyZenith: new THREE.Color('#23427a'),
    skyHorizon: new THREE.Color('#f4a874'),
    sunGlow: new THREE.Color('#ffd38e'),
    fogColor: new THREE.Color('#daa88a'),
    fogDensity: 0.00042,
    waterDeep: new THREE.Color('#394e55'),
    waterShallow: new THREE.Color('#6a5941'),
    exposure: 1.12,
    nightFactor: 0.50, windowGlow: .72, signageGlow: 0.80, goldenHaze: 0,
    cloudTint: new THREE.Color('#ffc79e'),
  },
  night: {
    // Deep blue-hour coastal twilight moonlit fill so pitched Jiageng roofs & trees remain sculpted and legible!
    sunAzimuth: 215,
    sunElevation: 36,
    sunColor: new THREE.Color('#9ec4f5'),
    sunIntensity: 0.78,
    hemiSky: new THREE.Color('#325180'),
    hemiGround: new THREE.Color('#262c38'),
    hemiIntensity: 0.72,
    skyZenith: new THREE.Color('#091326'),
    skyHorizon: new THREE.Color('#1c3357'),
    sunGlow: new THREE.Color('#c2daf8'),
    fogColor: new THREE.Color('#162742'),
    fogDensity: 0.00054,
    waterDeep: new THREE.Color('#081624'),
    waterShallow: new THREE.Color('#10273c'),
    exposure: 1.22,
    nightFactor: 1.0, windowGlow: 1, signageGlow: 1.0, goldenHaze: 0,
    cloudTint: new THREE.Color('#364f78'),
  },
};

export class SkySystem {
  public sunLight: THREE.DirectionalLight;
  public hemiLight: THREE.HemisphereLight;
  public skyMesh: THREE.Mesh;
  public currentMode: SkyTimeOfDay = 'day';
  public currentNightFactor = 0.0;

  private renderer: THREE.WebGLRenderer;
  private scene: THREE.Scene;
  private materials: CampusMaterials;
  private waterUniforms: WaterUniforms;
  private skyUniforms: Record<string, THREE.IUniform<unknown>>;
  private currentState: LightingPreset;
  private targetState: LightingPreset;
  private nightLights: THREE.PointLight[] = [];
  private pmrem: THREE.PMREMGenerator;
  private envRenderTarget: THREE.WebGLRenderTarget | null = null;
  private envDirty = true;
  private envTimer = 0;
  private v4Day: LightingPreset | null = null;
  private v4ShadowExtent = 230;
  private v4ShadowMapSize = 2048;
  private tmpSunDir = new THREE.Vector3();
  private tmpLightRight = new THREE.Vector3();
  private tmpLightUp = new THREE.Vector3();
  private tmpWorldUp = new THREE.Vector3(0, 1, 0);
  private tmpShadowFocus = new THREE.Vector3();
  private hazeGold = new THREE.Color('#ffd598');
  private tmpCamForward = new THREE.Vector3();

  constructor(
    scene: THREE.Scene,
    renderer: THREE.WebGLRenderer,
    materials: CampusMaterials,
    waterUniforms: WaterUniforms,
  ) {
    this.scene = scene;
    this.renderer = renderer;
    this.materials = materials;
    this.waterUniforms = waterUniforms;

    this.currentState = this.clonePreset(PRESETS.day);
    this.targetState = this.clonePreset(PRESETS.day);

    const isMobileShadow = Boolean(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
    const shadowSize = isMobileShadow ? 1024 : 2048;
    this.sunLight = new THREE.DirectionalLight('#fff9ee', 2.65);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(shadowSize, shadowSize);
    this.sunLight.shadow.camera.near = 20;
    this.sunLight.shadow.camera.far = 1550;
    const d = 580;
    this.sunLight.shadow.camera.left = -d;
    this.sunLight.shadow.camera.right = d;
    this.sunLight.shadow.camera.top = d;
    this.sunLight.shadow.camera.bottom = -d;
    this.sunLight.shadow.bias = -0.00045;
    this.sunLight.shadow.normalBias = 0.06;
    scene.add(this.sunLight);
    scene.add(this.sunLight.target);

    this.hemiLight = new THREE.HemisphereLight('#a2d4fc', '#75746a', 0.96);
    scene.add(this.hemiLight);

    scene.fog = new THREE.FogExp2('#c3dced', 0.00034);

    // Load REAL CC0 Poly Haven photographed cloudy skies (day + sunset) for photo-grade sky dome & PMREM window/water reflections!
    const texLoader = new THREE.TextureLoader();
    const dummyTex = new THREE.DataTexture(new Uint8Array([140, 185, 228, 255]), 1, 1);
    dummyTex.needsUpdate = true;

    this.skyUniforms = {
      uTime: { value: 0 },
      uContinuousSky: { value: 0 },
      uSunDir: { value: new THREE.Vector3(0.4, 0.7, 0.5).normalize() },
      uZenith: { value: this.currentState.skyZenith.clone() },
      uHorizon: { value: this.currentState.skyHorizon.clone() },
      uSunGlow: { value: this.currentState.sunGlow.clone() },
      uCloudTint: { value: this.currentState.cloudTint.clone() },
      uNight: { value: 0 },
      uDayPhoto: { value: dummyTex },
      uSunsetPhoto: { value: dummyTex },
      uHasDayPhoto: { value: 0 },
      uHasSunsetPhoto: { value: 0 },
      uSunsetBlend: { value: 0 },
    };

    texLoader.load('/textures/sky_day_clouds.jpg?v=5', (t) => {
      t.colorSpace = THREE.SRGBColorSpace;
      t.wrapS = THREE.RepeatWrapping;
      t.wrapT = THREE.ClampToEdgeWrapping;
      this.skyUniforms.uDayPhoto.value = t;
      this.skyUniforms.uHasDayPhoto.value = 1.0;
      this.envDirty = true;
      this.envTimer = 0.3;
    });
    texLoader.load('/textures/sky_sunset_clouds.jpg?v=5', (t) => {
      t.colorSpace = THREE.SRGBColorSpace;
      t.wrapS = THREE.RepeatWrapping;
      t.wrapT = THREE.ClampToEdgeWrapping;
      this.skyUniforms.uSunsetPhoto.value = t;
      this.skyUniforms.uHasSunsetPhoto.value = 1.0;
      this.envDirty = true;
    });

    const skyGeo = new THREE.SphereGeometry(2800, 48, 28);
    const skyMat = new THREE.ShaderMaterial({
      uniforms: this.skyUniforms,
      side: THREE.BackSide,
      depthWrite: false,
      vertexShader: /* glsl */ `
        varying vec3 vDir;
        void main() {
          vDir = normalize(position);
          vec4 wp = modelMatrix * vec4(position, 1.0);
          gl_Position = projectionMatrix * viewMatrix * wp;
        }
      `,
      fragmentShader: /* glsl */ `
        precision highp float;
        varying vec3 vDir;
        uniform float uTime;
        uniform float uContinuousSky;
        uniform vec3 uSunDir;
        uniform vec3 uZenith;
        uniform vec3 uHorizon;
        uniform vec3 uSunGlow;
        uniform vec3 uCloudTint;
        uniform float uNight;
        uniform sampler2D uDayPhoto;
        uniform sampler2D uSunsetPhoto;
        uniform float uHasDayPhoto;
        uniform float uHasSunsetPhoto;
        uniform float uSunsetBlend;

        float hash(vec2 p) {
          return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
        }

        void main() {
          vec3 dir = normalize(vDir);
          float h = clamp(dir.y, 0.0, 1.0);
          vec3 sky = mix(uHorizon, uZenith, pow(h, 0.55));

          // Sample REAL photographed equirectangular cloudy sky dome (kloofendal_48d / kloppenheim_06)!
          // Leave longitude continuous across the day panorama's repeat seam for correct mip derivatives.
          float longitude = atan(dir.z, dir.x) / 6.2831853 + 0.38 + uTime * 0.00025;
          vec2 equirectUv = vec2(
            uContinuousSky > 0.5 ? longitude : fract(longitude),
            clamp(asin(clamp(dir.y, -1.0, 1.0)) / 3.14159265 + 0.5, 0.01, 0.99)
          );
          if (uHasDayPhoto > 0.5 && uNight < 0.85) {
            vec3 dayCol = texture2D(uDayPhoto, equirectUv).rgb;
            vec3 sunCol = uHasSunsetPhoto > 0.5 ? texture2D(uSunsetPhoto, equirectUv).rgb : dayCol * vec3(1.12, 0.84, 0.68);
            vec3 photoSky = mix(dayCol, sunCol, clamp(uSunsetBlend, 0.0, 1.0));
            float photoWeight = (1.0 - smoothstep(0.45, 0.92, uNight)) * smoothstep(-0.08, 0.06, dir.y);
            sky = mix(sky, photoSky, photoWeight * 0.94);
          }

          float sunCos = max(dot(dir, normalize(uSunDir)), 0.0);
          float mieHalo = pow(sunCos, 10.0) * 0.24 + pow(sunCos, 64.0) * 0.32;
          float sunDisc = smoothstep(0.99980, 0.99996, sunCos) * (18.0 - uNight * 17.5);
          sky += uSunGlow * (mieHalo + sunDisc) * (0.45 + uSunsetBlend * 0.4);

          if (uNight > 0.25 && dir.y > 0.08) {
            vec2 starGrid = floor(dir.xz / (dir.y + 0.25) * 145.0);
            float s = hash(starGrid);
            if (s > 0.993) {
              float twinkle = 0.55 + 0.45 * sin(uTime * 3.0 + s * 900.0);
              float starAlpha = smoothstep(0.25, 0.95, uNight) * smoothstep(0.08, 0.35, dir.y) * twinkle;
              sky += vec3(0.86, 0.93, 1.0) * starAlpha * 0.95;
            }
          }

          // Smooth horizon coastal haze band blending seamlessly into distant Tianma Mountain fog
          float band = exp(-abs(dir.y) * 18.0);
          sky = mix(sky, uHorizon, band * 0.42);
          if (dir.y < -0.02) {
            sky = mix(uHorizon, vec3(.194,.174,.143) * (1.-.95*uNight), smoothstep(.02,.26,-dir.y));
          }

          gl_FragColor = vec4(sky, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }
      `,
    });

    this.skyMesh = new THREE.Mesh(skyGeo, skyMat);
    for (const obj of [this.skyMesh, this.sunLight, this.hemiLight]) obj.layers.enable(3);
    scene.add(this.skyMesh);

    this.pmrem = new THREE.PMREMGenerator(renderer);
    this.pmrem.compileEquirectangularShader();

    this.applyState();
    this.bakeSkyEnvironment();
  }

  /** Bakes the live procedural Rayleigh/Mie sky dome into a PMREM HDRI environment map for crisp physical glass & metal reflections! */
  private bakeSkyEnvironment() {
    const envScene = new THREE.Scene();
    const envSky = new THREE.Mesh(this.skyMesh.geometry, this.skyMesh.material);
    envScene.add(envSky);
    const prev = this.envRenderTarget;
    this.envRenderTarget = this.pmrem.fromScene(envScene, 0.009, 1, 3200); // dome radius 2800 m, default far=100 clips the sky
    this.scene.environment = this.envRenderTarget.texture;
    if (prev) prev.dispose();
    this.envDirty = false;
  }

  public addNightAccentLights(positions: [number, number, number][]) {
    for (const [x, y, z] of positions) {
      const pl = new THREE.PointLight('#ffbe6b', 0, 130, 1.55);
      pl.position.set(x, y, z);
      pl.layers.enable(3);
      this.scene.add(pl);
      this.nightLights.push(pl);
    }
  }

  public setTimeOfDay(mode: SkyTimeOfDay, immediate = false) {
    if(!this.skyMesh.visible || !Object.hasOwn(PRESETS,mode)) return;
    this.currentMode = mode;
    const preset = this.clonePreset(mode === 'day' && this.v4Day ? this.v4Day : PRESETS[mode]);
    this.targetState = preset;
    if (immediate) {
      this.currentState = this.clonePreset(preset);
      this.applyState();
      this.bakeSkyEnvironment();
      this.envDirty = false;
      this.envTimer = 0.0;
    } else {
      this.envDirty = true;
      this.envTimer = 0.0;
    }
  }

  /** Declination -12°, apparent solar time 14:50 at the project's reference latitude.
   * Three's +Z is south. The renderer measures azimuth from +Z toward +X.
   */
  public useV4Daylight(studio: boolean) {
    this.skyUniforms.uContinuousSky.value = 1;
    const rad = THREE.MathUtils.degToRad;
    const phi = rad(24.606319), dec = rad(-12), hour = rad(42.5);
    const east = -Math.cos(dec) * Math.sin(hour);
    const south = Math.sin(phi) * Math.cos(dec) * Math.cos(hour) - Math.cos(phi) * Math.sin(dec);
    const up = Math.sin(phi) * Math.sin(dec) + Math.cos(phi) * Math.cos(dec) * Math.cos(hour);
    const day = this.clonePreset(PRESETS.day);
    day.sunAzimuth = THREE.MathUtils.radToDeg(Math.atan2(east, south));
    day.sunElevation = THREE.MathUtils.radToDeg(Math.asin(up));
    day.sunIntensity = studio ? 3.0 : 3.48;
    day.sunColor.set(studio ? '#ffffff' : '#fff1da');
    day.hemiSky.set(studio ? '#f0f1f3' : '#c9e3ff');
    day.hemiGround.set(studio ? '#acacac' : '#9d957e');
    day.hemiIntensity = studio ? 1.1 : 0.84;
    day.exposure = studio ? 0.92 : 0.97;
    this.scene.environmentIntensity = .64;
    if (studio) {
      this.skyMesh.visible = false;
      this.scene.background = new THREE.Color('#abb3be');
      this.scene.environmentIntensity = 0;
      this.scene.environment = null;
      day.fogColor.set('#c1c9d0');
    }
    this.v4Day = day;
    const isMobileShadow = Boolean(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
    const shadowExtent = studio ? 165 : (isMobileShadow ? 150 : 230);
    this.v4ShadowExtent = shadowExtent;
    this.v4ShadowMapSize = isMobileShadow ? 1024 : Math.min(3072, this.renderer.capabilities.maxTextureSize);
    this.sunLight.shadow.mapSize.setScalar(this.v4ShadowMapSize);
    this.sunLight.shadow.radius = 1.6;
    const shadow = this.sunLight.shadow;
    Object.assign(shadow.camera, {
      left: -shadowExtent,
      right: shadowExtent,
      top: shadowExtent,
      bottom: -shadowExtent,
      near: 180,
      far: 1220,
    });
    shadow.camera.updateProjectionMatrix();
    shadow.bias = -0.00022;
    shadow.normalBias = 0.055;
    this.currentState = this.clonePreset(day);
    this.targetState = this.clonePreset(day);
    this.applyState();
    this.envDirty = true;
  }

  /**
   * Isolated warm afternoon Xiamen sunlight pass (?sun=warm) illuminating the SW/SSE front faces
   * of South Gate arch, guardhouses, Admin Tower & palm canopies (matching sjy_south_gate_photo_2.jpg!).
   * Strictly separated from default `day` lighting so geometry vs lighting comparisons stay decoupled.
   */
  public applyWarmPhotoSun() {
    const warm: LightingPreset = {
      sunAzimuth: 322, // Shining from SW (+Z, -X) directly onto South Gate front arch & Admin Tower SSE facade!
      sunElevation: 24,
      sunColor: new THREE.Color('#ffe5be'),
      sunIntensity: 3.45,
      hemiSky: new THREE.Color('#c8e4ff'),
      hemiGround: new THREE.Color('#9c9382'),
      hemiIntensity: 1.52,
      skyZenith: new THREE.Color('#1d68c4'),
      skyHorizon: new THREE.Color('#c8e0f5'),
      sunGlow: new THREE.Color('#fff2d2'),
      fogColor: new THREE.Color('#cbe0f0'),
      fogDensity: 0.00020,
      waterDeep: new THREE.Color('#0c2524'),
      waterShallow: new THREE.Color('#1a3a36'),
      exposure: 1.24,
      nightFactor: 0.0, windowGlow: .06, signageGlow: 0.0, goldenHaze: 0,
      cloudTint: new THREE.Color('#fff8ed'),
    };
    this.currentState = this.clonePreset(warm);
    this.targetState = this.clonePreset(warm);
    this.applyState();
    this.envDirty = true;
    this.envTimer = 0.2;
  }

  /**
   * Gate 2 (门禁二) clean studio lighting for color-coded architectural whitebox (?whitebox=1).
   * Strictly isolated from default / V2 / V3 modes.
   */
  public applyWhiteboxStudio() {
    this.skyMesh.visible = false;
    this.scene.background = new THREE.Color('#edf1f5');
    const studio: LightingPreset = {
      sunAzimuth: 222,
      sunElevation: 48,
      sunColor: new THREE.Color('#ffffff'),
      sunIntensity: 1.75,
      hemiSky: new THREE.Color('#ffffff'),
      hemiGround: new THREE.Color('#c7ced6'),
      hemiIntensity: 1.48,
      skyZenith: new THREE.Color('#edf1f5'),
      skyHorizon: new THREE.Color('#edf1f5'),
      sunGlow: new THREE.Color('#ffffff'),
      fogColor: new THREE.Color('#edf1f5'),
      fogDensity: 0.00009,
      waterDeep: new THREE.Color('#9cc7df'),
      waterShallow: new THREE.Color('#aed2e6'),
      exposure: 1.05,
      nightFactor: 0.0, windowGlow: .06, signageGlow: 0.0, goldenHaze: 0,
      cloudTint: new THREE.Color('#ffffff'),
    };
    this.currentState = this.clonePreset(studio);
    this.targetState = this.clonePreset(studio);
    this.applyState();
    this.scene.environment = null;
    this.envDirty = false;
  }

  public update(dt: number, elapsed: number, cameraPos: THREE.Vector3, camera?: THREE.Camera) {
    this.skyMesh.position.copy(cameraPos);
    this.skyUniforms.uTime.value = elapsed;
    if (camera) camera.getWorldDirection(this.tmpCamForward);
    if (this.v4Day) {
      // Smooth, continuous focus point snapped strictly to light-space shadow-map texels
      // -> ZERO shadow-edge shimmering/crawling and ZERO discontinuous frustum teleport flashes!
      const rawFocus = this.tmpShadowFocus;
      if (camera) {
        // At overview altitude, aim the same fixed, snapped atlas at the
        // visible buildings instead of the empty ground below the drone.
        const aerial = THREE.MathUtils.smoothstep(cameraPos.y,95,265);
        const lookAhead = THREE.MathUtils.lerp(THREE.MathUtils.clamp(cameraPos.y*.9,18,175),
          THREE.MathUtils.clamp((cameraPos.y-12)/Math.max(.22,-this.tmpCamForward.y),175,1150),aerial);
        rawFocus.set(
          THREE.MathUtils.clamp(cameraPos.x + this.tmpCamForward.x * lookAhead, -580, 620),
          12,
          THREE.MathUtils.clamp(cameraPos.z + this.tmpCamForward.z * lookAhead, -560, 620),
        );
      } else {
        rawFocus.set(
          THREE.MathUtils.clamp(cameraPos.x, -580, 620),
          12,
          THREE.MathUtils.clamp(cameraPos.z, -560, 620),
        );
      }
      const c = this.currentState;
      const az = THREE.MathUtils.degToRad(c.sunAzimuth);
      const el = THREE.MathUtils.degToRad(c.sunElevation);
      this.tmpSunDir.set(
        Math.cos(el) * Math.sin(az),
        Math.sin(el),
        Math.cos(el) * Math.cos(az),
      ).normalize();
      this.tmpLightRight.crossVectors(this.tmpWorldUp, this.tmpSunDir).normalize();
      this.tmpLightUp.crossVectors(this.tmpSunDir, this.tmpLightRight).normalize();

      const texelSize = (this.v4ShadowExtent * 2) / this.v4ShadowMapSize;
      const u = Math.floor(rawFocus.dot(this.tmpLightRight) / texelSize) * texelSize;
      const v = Math.floor(rawFocus.dot(this.tmpLightUp) / texelSize) * texelSize;
      const w = rawFocus.dot(this.tmpSunDir);

      this.sunLight.target.position
        .set(0, 0, 0)
        .addScaledVector(this.tmpLightRight, u)
        .addScaledVector(this.tmpLightUp, v)
        .addScaledVector(this.tmpSunDir, w);
    }

    const k = Math.min(1, dt * 2.6);
    const c = this.currentState;
    const t = this.targetState;

    const turn = THREE.MathUtils.euclideanModulo(t.sunAzimuth-c.sunAzimuth+180,360)-180;
    c.sunAzimuth = Math.abs(turn)<.001 ? t.sunAzimuth : c.sunAzimuth+turn*k;
    c.sunElevation += (t.sunElevation - c.sunElevation) * k;
    c.sunColor.lerp(t.sunColor, k);
    c.sunIntensity += (t.sunIntensity - c.sunIntensity) * k;
    c.hemiSky.lerp(t.hemiSky, k);
    c.hemiGround.lerp(t.hemiGround, k);
    c.hemiIntensity += (t.hemiIntensity - c.hemiIntensity) * k;
    c.skyZenith.lerp(t.skyZenith, k);
    c.skyHorizon.lerp(t.skyHorizon, k);
    c.sunGlow.lerp(t.sunGlow, k);
    c.fogColor.lerp(t.fogColor, k);
    c.fogDensity += (t.fogDensity - c.fogDensity) * k;
    c.waterDeep.lerp(t.waterDeep, k);
    c.waterShallow.lerp(t.waterShallow, k);
    c.exposure += (t.exposure - c.exposure) * k;
    c.nightFactor += (t.nightFactor - c.nightFactor) * k;
    c.cloudTint.lerp(t.cloudTint, k);
    c.windowGlow += (t.windowGlow-c.windowGlow)*k;
    c.signageGlow += (t.signageGlow - c.signageGlow) * k;
    c.goldenHaze += (t.goldenHaze-c.goldenHaze)*k;

    this.applyState();

    // Refresh PMREM HDRI sky reflections periodically during time-of-day transitions
    if (this.envDirty && this.skyMesh.visible) {
      this.envTimer += dt;
      if (this.envTimer > 0.55) {
        this.bakeSkyEnvironment();
        const remaining = Math.abs(c.sunAzimuth-t.sunAzimuth)+Math.abs(c.sunElevation - t.sunElevation) + Math.abs(c.nightFactor - t.nightFactor);
        this.envDirty = remaining > 0.04;
        this.envTimer = 0;
      }
    }
  }

  private applyState() {
    const c = this.currentState;
    const az = THREE.MathUtils.degToRad(c.sunAzimuth);
    const el = THREE.MathUtils.degToRad(c.sunElevation);
    const sunDir = new THREE.Vector3(
      Math.cos(el) * Math.sin(az),
      Math.sin(el),
      Math.cos(el) * Math.cos(az),
    ).normalize();

    this.sunLight.position.copy(sunDir).multiplyScalar(680);
    if (!this.v4Day) this.sunLight.target.position.set(60, 0, 60);
    if (this.v4Day) this.sunLight.position.add(this.sunLight.target.position);
    this.sunLight.target.updateMatrixWorld();
    this.sunLight.color.copy(c.sunColor);
    this.sunLight.intensity = c.sunIntensity;

    this.hemiLight.color.copy(c.hemiSky);
    this.hemiLight.groundColor.copy(c.hemiGround);
    this.hemiLight.intensity = c.hemiIntensity;

    const fog = this.scene.fog as THREE.FogExp2;
    const facing = THREE.MathUtils.smoothstep(this.tmpCamForward.dot(sunDir),-.58,.92);
    fog.color.copy(c.fogColor).lerp(this.hazeGold,c.goldenHaze*facing*.87);
    nightGlowUniform.value = this.skyMesh.visible ? c.windowGlow : 0;
    signageGlowUniform.value = this.skyMesh.visible ? c.signageGlow : 0;
    fog.density = c.fogDensity;

    this.renderer.toneMappingExposure = c.exposure;

    (this.skyUniforms.uSunDir.value as THREE.Vector3).copy(sunDir);
    (this.skyUniforms.uZenith.value as THREE.Color).copy(c.skyZenith);
    (this.skyUniforms.uHorizon.value as THREE.Color).copy(c.skyHorizon);
    (this.skyUniforms.uSunGlow.value as THREE.Color).copy(c.sunGlow);
    (this.skyUniforms.uCloudTint.value as THREE.Color).copy(c.cloudTint);
    this.skyUniforms.uNight.value = c.nightFactor;
    this.skyUniforms.uSunsetBlend.value = THREE.MathUtils.clamp((26.0 - c.sunElevation) / 14.0, 0.0, 1.0);

    this.waterUniforms.uSunDir.value.copy(sunDir);
    this.waterUniforms.uSunColor.value.copy(c.sunColor);
    this.waterUniforms.uSkyHorizon.value.copy(c.skyHorizon);
    this.waterUniforms.uSkyZenith.value.copy(c.skyZenith);
    this.waterUniforms.uDeepColor.value.copy(c.waterDeep);
    this.waterUniforms.uShallowColor.value.copy(c.waterShallow);
    this.waterUniforms.uFogColor.value.copy(fog.color);
    this.waterUniforms.uFogDensity.value = c.fogDensity;
    this.waterUniforms.uNight.value = c.nightFactor;

    this.currentNightFactor = c.nightFactor;
    for (const item of this.materials.nightEmissiveMaterials) {
      item.mat.emissiveIntensity = c.nightFactor * item.maxIntensity;
    }
    const accentPower = Math.max(0, (c.nightFactor - 0.2) / 0.8) * 56;
    for (const pl of this.nightLights) {
      pl.intensity = accentPower;
    }
  }

  private clonePreset(p: LightingPreset): LightingPreset {
    return {
      sunAzimuth: p.sunAzimuth,
      sunElevation: p.sunElevation,
      sunColor: p.sunColor.clone(),
      sunIntensity: p.sunIntensity,
      hemiSky: p.hemiSky.clone(),
      hemiGround: p.hemiGround.clone(),
      hemiIntensity: p.hemiIntensity,
      skyZenith: p.skyZenith.clone(),
      skyHorizon: p.skyHorizon.clone(),
      sunGlow: p.sunGlow.clone(),
      fogColor: p.fogColor.clone(),
      fogDensity: p.fogDensity,
      waterDeep: p.waterDeep.clone(),
      waterShallow: p.waterShallow.clone(),
      exposure: p.exposure,
      nightFactor: p.nightFactor,
      windowGlow: p.windowGlow,
      signageGlow: p.signageGlow,
      goldenHaze: p.goldenHaze,
      cloudTint: p.cloudTint.clone(),
    };
  }
}
