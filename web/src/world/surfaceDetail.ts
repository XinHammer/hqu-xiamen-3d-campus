import * as THREE from 'three';
import { getTerrainHeight } from './terrainElevation';

export const nightGlowUniform = { value: 0.0 };
export const signageGlowUniform = { value: 0.0 };

// Contact shading stays at the foot of a hillside wall. Red-channel
// samples use 5 cm steps and bilinear filtering, shared across all campuses.
let ground: THREE.DataTexture | undefined;
function elevationMap() {
  if (ground) return ground;
  const bytes=new Uint8Array(606*532);
  for(let i=0;i<bytes.length;i++){
    bytes[i]=Math.min(255,Math.round(getTerrainHeight((i%606)*3-810,Math.floor(i/606)*3-990)*20));
  }
  ground=new THREE.DataTexture(bytes,606,532,THREE.RedFormat);
  ground.minFilter=ground.magFilter=THREE.LinearFilter;
  ground.needsUpdate=true;
  return ground;
}

// One mipmapped data texture for every building and site material. The four
// channels hold independent stone grain, pores, clouding and runoff fields.
let shared: THREE.DataTexture | undefined;
function detailMap() {
  if (shared) return shared;
  const n=512, data=new Uint8Array(n*n*4);
  let seed=971;
  const random=()=> (seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296;
  for(let c=0;c<4;c++){
    const grid=[512,128,16,6][c];
    const values=Float32Array.from({length:grid*grid},random);
    const at=(x:number,y:number)=>values[(y%grid)*grid+(x%grid)];
    for(let i=0;i<n*n;i++){
      const x=(i%n)*grid/n,y=Math.floor(i/n)*grid/n;
      const a=Math.floor(x),b=Math.floor(y);
      const u=THREE.MathUtils.smoothstep(x-a,0,1),v=THREE.MathUtils.smoothstep(y-b,0,1);
      data[i*4+c]=255*((at(a,b)*(1-u)+at(a+1,b)*u)*(1-v)+(at(a,b+1)*(1-u)+at(a+1,b+1)*u)*v);
    }
  }
  shared=new THREE.DataTexture(data,n,n);
  shared.wrapS=shared.wrapT=THREE.RepeatWrapping;
  shared.generateMipmaps=true;
  shared.minFilter=THREE.LinearMipmapLinearFilter;
  shared.magFilter=THREE.LinearFilter;
  shared.needsUpdate=true;
  return shared;
}

type Finish='glass'|'masonry'|'metal'|'lawn'|'stone'|'bank'|'paint'|'asphalt'|'ribbon';
const common = /* glsl */ `
  varying vec3 vSite;
  uniform sampler2D siteDetail;
  float roomHash(vec2 p) {
    vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
  }
`;

const finishes:Record<Finish,string>={
  glass: `
    // Project onto the facade tangent, including diagonally oriented buildings.
    vec2 tangent=normalize(vec2(wn.z,-wn.x)+vec2(.00001,0.));
    vec2 room=vec2(dot(p.xz,tangent)/2.9,(p.y-.32)/3.85);
    vec2 fw=fwidth(room);
    vec2 cell=floor(room);
    vec2 local=fract(room);
    float r=roomHash(cell);
    float closeUp=1.-smoothstep(.04,.43,max(fw.x,fw.y));
    float blinds=step(.59,r)*smoothstep(.0,.025,local.y-1.25*(1.-r));
    float slat=sin(room.y*149.)*(1.-smoothstep(.002,.036,fw.y));
    float curtain=1.-smoothstep(.12,.16,abs(local.x-.22));
    float slab=smoothstep(.03,.13,local.y)*(1.-smoothstep(.89,1.,local.y));
    float interior=(.39+.82*r+.22*curtain+.34*blinds+.12*slat*blinds)*(.54+.46*slab);
    diffuseColor.rgb*=mix(.91,interior,closeUp);
    roughnessFactor+=.012*(r-.5)*closeUp;
    // Soften night-time moonlight GGX specular spikes on tilted roof skylights/clerestories
    // so upward-facing glass never blooms into white hotspots while vertical facades stay crisp.
    float roofGlassMask=smoothstep(.18,.62,abs(wn.y));
    roughnessFactor=max(roughnessFactor,mix(.087,.44,roofGlassMask*smoothstep(.25,.95,uNightGlow)));
  `,
  metal: '',
  masonry: `
    vec3 axis=pow(abs(wn),vec3(5.));
    axis/=dot(axis,vec3(1.));
    vec4 grit=texture2D(siteDetail,p.zy*.33)*axis.x+texture2D(siteDetail,p.xz*.33)*axis.y+
              texture2D(siteDetail,p.xy*.33)*axis.z;
    vec2 face=vec2(p.x*.79+p.z*.61,p.y);
    float drip=texture2D(siteDetail,face*vec2(.41,.032)).b;
    float stain=texture2D(siteDetail,p.xz*.037+vec2(.0,p.y*.017)).a;
    float top=smoothstep(.72,.96,wn.y)*smoothstep(3.,7.,p.y);
    vec2 seams=p.xz*mat2(.8,.6,-.6,.8)/vec2(1.12,7.6);
    vec2 aa=max(fwidth(seams),vec2(.001));
    vec2 groove=1.-smoothstep(vec2(0.),aa+vec2(.023,.006),abs(fract(seams+.5)-.5));
    float joint=max(groove.x*min(1.,.035/aa.x),groove.y*min(1.,.009/aa.y));
    float floorTint=texture2D(siteDetail,vec2(floor(p.y/3.8)*.15,.54)).a;
    float runs=smoothstep(.48,.97,drip)*(.05+.13*stain);
    float mottling=grit.r*.20+grit.g*.09+grit.b*.067+grit.a*.06-.209;
    diffuseColor.rgb*=1.+mottling+.08*(floorTint-.5)-runs*(1.-axis.y);
    diffuseColor.rgb*=mix(vec3(1.),vec3(.96,.892,.817)*(.63+.53*stain-.47*joint),top);
    roughnessFactor=clamp(roughnessFactor+.17*(grit.g-.5)+top*.12,.35,.98);
    normal=normalize(normal+mat3(viewMatrix)*vec3(grit.rg-.5,grit.b-.5)*.097);
    float grade=texture2D(siteGrade,((p.xz+vec2(810.,990.))/3.+.5)/vec2(606.,532.)).r*12.75;
    float contact=mix(.62,1.,smoothstep(0.,3.2,p.y-grade));
    diffuseColor.rgb*=vec3(.93,.898,.838)*contact*mix(.68,1.,smoothstep(-1.,-.25,wn.y));
  `,
  stone: `
    diffuseColor.rgb*=.83+.21*macro+.13*meso+.17*(micro.r-.5);
  `,
  bank: `
    float wet=1.-smoothstep(-.67,-.22,p.y+.12*(meso-.5)+.05*micro.b);
    diffuseColor.rgb*=mix(vec3(.91+.16*macro),vec3(.36,.39,.26),wet);
    roughnessFactor*=1.-.32*wet;
  `,
  lawn: `
    vec4 tuft=texture2D(siteDetail,(p.xz+p.y*vec2(.7,.52))*mat2(.78,.625,-.625,.78)*.27);
    diffuseColor.rgb*=.68+.39*tuft.g+.18*tuft.b;
    normal=normalize(normal+mat3(viewMatrix)*vec3(tuft.rg-.5,tuft.b-.5)*.19);
    float patchiness=macro*.49+meso*.32+tuft.b*.19;
    diffuseColor.rgb*=.48+.87*patchiness+.28*(micro.r-.5)+.21*(micro.g-.5);
    diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.23,.165,.087),smoothstep(.64,.94,patchiness)*.58);
    diffuseColor.rgb+=vec3(.024,.029,.018)*pow(1.-abs(dot(normal,normalize(vViewPosition))),3.);
  `,
  paint: `
    float wear=.16+smoothstep(.69,.96,micro.r)*.57+.21*micro.b+.12*meso;
    diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.116,.115,.112),min(.93,wear));
  `,
  asphalt: `
    diffuseColor.rgb*=vec3(0.94,0.93,0.91);
    float repair=smoothstep(.58,.64,macro*.74+meso*.26);
    diffuseColor.rgb*=.9+.18*meso+.09*macro-.14*repair+.45*(micro.r-.5)+.11*(micro.g-.5);
    roughnessFactor=clamp(roughnessFactor+.12*(micro.g-.5)-.06*repair,.46,.98);
  `,
  ribbon: `
    float edgeM=min(vMapUv.x,1.-vMapUv.x)*vRoadWidth;
    diffuseColor.rgb*=mix(.57,1.,smoothstep(.0,.36,edgeM));
  `,
};

export function surfaceDetail(mat:THREE.MeshStandardMaterial,kind:Finish, verge?:THREE.Texture) {
  const road=kind==='ribbon';
  const site=!['glass','metal','masonry'].includes(kind);
  mat.customProgramCacheKey=()=> 'hqu100-'+kind+(verge?'-edge':'');
  mat.onBeforeCompile=shader=>{
    shader.uniforms.siteDetail={value:detailMap()};
    if(verge) shader.uniforms.vergeMask={value:verge};
    shader.vertexShader='varying vec3 vSite;\n'+(road?'attribute float roadWidth; varying float vRoadWidth;\n':'')+
      shader.vertexShader.replace('#include <project_vertex>',`
        vec4 sitePos=vec4(transformed,1.);
        #ifdef USE_INSTANCING
          sitePos=instanceMatrix*sitePos;
        #endif
        vSite=(modelMatrix*sitePos).xyz;
        ${road?'vRoadWidth=roadWidth;':''}
        #include <project_vertex>`);
    shader.fragmentShader=common+(verge?'uniform sampler2D vergeMask;\n':'')+(road?'varying float vRoadWidth;\n':'')+shader.fragmentShader
      .replace('#include <normal_fragment_maps>',`
        #include <normal_fragment_maps>
        vec3 p=vSite;
        vec3 wn=inverseTransformDirection(normal,viewMatrix);
        ${site?`
          vec4 micro=texture2D(siteDetail,p.xz*.52);
          float meso=texture2D(siteDetail,p.xz*.082).a;
          float macro=texture2D(siteDetail,p.xz*mat2(.83,.56,-.56,.83)*.0093+meso*.043).a;
        `:''}
        ${road?finishes.asphalt:''}
        ${finishes[kind]}
        ${verge?`
          float edge=texture2D(vergeMask,p.xz/1280.+.5).r;
          edge*=1.-smoothstep(627.,639.,max(abs(p.x),abs(p.z)));
          diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.142,.109,.066),edge*(.28+.4*micro.a));
          diffuseColor.rgb*=1.-.18*edge;
        `:''}
      `);
    if(kind==='masonry'){
      shader.uniforms.siteGrade={value:elevationMap()};
      shader.fragmentShader='uniform sampler2D siteGrade;\n'+shader.fragmentShader;
    }
    if(kind==='glass'){
      shader.uniforms.uNightGlow=nightGlowUniform;
      shader.fragmentShader='uniform float uNightGlow;\n'+shader.fragmentShader.replace(
        '#include <emissivemap_fragment>',`
        #include <emissivemap_fragment>
        // Deterministic occupancy and colour per room. Fade subpixel detail
        // towards the mean brightness of occupied and unoccupied windows.
        float cool=step(.86,roomHash(cell+vec2(27.,91.)));
        vec3 lamp=mix(vec3(1.,.74,.38),vec3(.83,.92,1.),cool);
        float opening=slab*(1.-.56*blinds)*(1.-.38*curtain);
        float light=r>.50 ? opening*(.7+1.1*(r-.50)) : 0.;
        vec3 lit=mix(vec3(.26,.20,.12),lamp*light,smoothstep(.06,.55,closeUp));
        totalEmissiveRadiance += lit*uNightGlow*1.75*(1.-smoothstep(.50,.92,abs(wn.y)));
      `);
    }
    // Three uses scene.environmentIntensity for implicit envMaps. Scale the
    // reflected radiance alone, leaving diffuse irradiance physically separate.
    if(kind==='glass'||kind==='metal'){
      shader.uniforms.siteReflectance={value:mat.envMapIntensity};
      shader.fragmentShader='uniform float siteReflectance;\n'+shader.fragmentShader.replace(
        '#include <envmap_physical_pars_fragment>',
        THREE.ShaderChunk.envmap_physical_pars_fragment.replace('return envMapColor.rgb * envMapIntensity;', 'return envMapColor.rgb * envMapIntensity * siteReflectance;'));
    }
  };
}

export function finishArchitecture(m:THREE.MeshStandardMaterial,name:string) {
  if(/water|pond|backboard|frosted|glass_block|skylight_frame|clay|court|flag|track|flower|solar|pool_lane/.test(name))return;
  if(/glazing|glass|clerestory|skylight|window|lib_(blue|ocean|mirror)|_igu/.test(name) ||
     (m.transparent && m.roughness<.24 && m.color.b>m.color.r*1.2)){
    const isRoofSkylight = /clerestory|skylight/.test(name);
    m.color.multiply(new THREE.Color(.115,.195,.295));
    m.roughness = isRoofSkylight ? .24 : .087;
    m.metalness = isRoofSkylight ? .16 : .235;
    m.envMapIntensity = isRoofSkylight ? 1.35 : 2.15;
    if(m.transparent) { m.opacity=.94; m.depthWrite=false; m.side=THREE.FrontSide; }
    surfaceDetail(m,'glass');
  } else if (/line_white|line_yellow/.test(name)) {
    m.color.set(name.includes('yellow')?'#cfa03a':'#dcdad2');
    surfaceDetail(m,'paint');
  } else if (/hedge|lawn|turf|leaf|palm|buxus|rubra|courtyard_green/.test(name)) {
    if (/courtyard_green|hedge/.test(name)) m.color.multiply(new THREE.Color(.51,.68,.31));
    surfaceDetail(m,'lawn');
  } else if(m.metalness>=.4 || /_alu_|mullion|metal|steel|_frame|chrome|rail|sign_/.test(name)){
    m.metalness=Math.max(m.metalness,.46);
    m.roughness=THREE.MathUtils.clamp(m.roughness,.2,.43);
    m.envMapIntensity=1.28;
    surfaceDetail(m,'metal');
  } else if(/road|asphalt/.test(name)){
    m.color.set('#4c4f54');
    surfaceDetail(m,'asphalt');
  } else if(/stone|granite|concrete|wall|roof|pillar|column|facade|stucco|plaster|ashlar|brick|plinth|terra|render|clad|cement|slab|white|cream|buff|parapet|beam|sand|tile|step|core|marble|bitumen|paving/.test(name)){
    surfaceDetail(m,'masonry');
  }
}

export type SignageGlowKind =
  | 'admin_red'
  | 'mortarboard_soffit'
  | 'landmark_gold'
  | 'motto_seal_red'
  | 'fixture_warm'
  | 'arch_soffit'
  | 'entrance_brass';

/**
 * Attaches V10.1 runtime night-signage & architectural-crown emissive shaders directly to
 * existing GLB materials (0 bytes model re-download). Strictly driven by `signageGlowUniform`
 * (day=0.0, dawn=0.15, golden=0.45, sunset=0.80, night=1.0; clay/whitebox=0.0).
 */
export function applySignageGlow(mat: THREE.MeshStandardMaterial, kind: SignageGlowKind) {
  const prevCompile = mat.onBeforeCompile;
  const prevCacheKey = mat.customProgramCacheKey;
  mat.customProgramCacheKey = () =>
    (prevCacheKey ? prevCacheKey.call(mat) : 'std') + '-hqu101-' + kind;

  const snippet: Record<SignageGlowKind, string> = {
    // Iconic HQU Admin Tower rooftop「華僑大學」LED channel letters:
    // pure deep China-red LED core (low green channel prevents ACESFilmic red->orange/yellow shift)
    // with darker extruded side-returns so Liao Chengzhi calligraphy strokes stay razor-sharp.
    admin_red: `
      vec3 sgWn = normalize(inverseTransformDirection(normal, viewMatrix));
      float sgFacing = abs(dot(normalize(normal), normalize(vViewPosition)));
      float sgEdge = mix(0.42, 1.0, smoothstep(0.06, 0.56, sgFacing)) * (1.0 - 0.48 * smoothstep(0.42, 0.84, abs(sgWn.y)));
      vec3 sgCore = mix(vec3(0.65, 0.008, 0.004), vec3(1.0, 0.018, 0.008), sgEdge);
      totalEmissiveRadiance += sgCore * (2.85 * sgEdge) * uSignageGlow;
    `,
    // Ultra-restrained warm-amber rim wash solely on the downward-facing mortarboard crown eaves soffit
    // so the iconic silhouette reads cleanly against the night sky without competing with「華僑大學」.
    mortarboard_soffit: `
      vec3 sgWn = normalize(inverseTransformDirection(normal, viewMatrix));
      float sgUnder = smoothstep(-0.22, -0.78, sgWn.y);
      float sgRamp = smoothstep(0.32, 1.0, uSignageGlow);
      totalEmissiveRadiance += vec3(0.95, 0.54, 0.18) * (0.105 * sgUnder * sgRamp);
    `,
    // South Gate / West Gate / Library gilded inscription calligraphy (warm ground-grazer illumination, ~45-50% of tower sign)
    landmark_gold: `
      float sgFacing = abs(dot(normalize(normal), normalize(vViewPosition)));
      float sgBevel = mix(0.58, 1.0, smoothstep(0.06, 0.54, sgFacing));
      totalEmissiveRadiance += vec3(1.0, 0.72, 0.28) * (0.94 * sgBevel) * uSignageGlow;
    `,
    // West Gate motto red carved seal accent
    motto_seal_red: `
      totalEmissiveRadiance += vec3(0.94, 0.14, 0.07) * 0.62 * uSignageGlow;
    `,
    // Architectural ground grazers / uplight & slot-light lenses on South Gate, West Gate & Library bridge
    fixture_warm: `
      totalEmissiveRadiance += vec3(1.0, 0.78, 0.42) * 1.12 * uSignageGlow;
    `,
    // Subtle warm-gold grazing wash on the underside soffits of the 3 South Gate stone arches
    arch_soffit: `
      vec3 sgWn = normalize(inverseTransformDirection(normal, viewMatrix));
      float sgUnder = smoothstep(-0.22, -0.82, sgWn.y);
      float sgRamp = smoothstep(0.35, 1.0, uSignageGlow);
      totalEmissiveRadiance += vec3(1.0, 0.70, 0.34) * (0.24 * sgUnder * sgRamp);
    `,
    // Subtle warm architectural sheen on Library burnished brass entrance
    entrance_brass: `
      float sgRamp = smoothstep(0.35, 1.0, uSignageGlow);
      totalEmissiveRadiance += vec3(0.96, 0.68, 0.28) * (0.26 * sgRamp);
    `,
  };

  mat.onBeforeCompile = (shader, renderer) => {
    prevCompile?.call(mat, shader, renderer);
    shader.uniforms.uSignageGlow = signageGlowUniform;
    shader.fragmentShader =
      'uniform float uSignageGlow;\n' +
      shader.fragmentShader.replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>\n${snippet[kind]}`,
      );
  };
  mat.needsUpdate = true;
}
