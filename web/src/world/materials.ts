import * as THREE from 'three';
import { surfaceDetail } from './surfaceDetail';

export type SiteFinish = 'bond' | 'slab' | 'parking' | 'teak' | 'pebble' | 'basalt';
export interface CampusMaterials {
  site: Record<SiteFinish, THREE.MeshStandardMaterial>;
  jiagengAcademic: THREE.MeshStandardMaterial;
  jiagengLibrary: THREE.MeshStandardMaterial;
  jiagengDorm: THREE.MeshStandardMaterial;
  adminTower: THREE.MeshStandardMaterial;
  corridorWall: THREE.MeshStandardMaterial;
  cityBuilding: THREE.MeshStandardMaterial;
  redBrickTrim: THREE.MeshStandardMaterial;
  whiteGranite: THREE.MeshStandardMaterial;
  darkGranite: THREE.MeshStandardMaterial;
  terracottaRoof: THREE.MeshStandardMaterial;
  modernRoof: THREE.MeshStandardMaterial;
  glassCanopy: THREE.MeshPhysicalMaterial;
  goldSign: THREE.MeshStandardMaterial;
  asphaltCampus: THREE.MeshStandardMaterial;
  asphaltCampusBranch: THREE.MeshStandardMaterial;
  asphaltJimei: THREE.MeshStandardMaterial;
  asphaltMunicipal: THREE.MeshStandardMaterial;
  asphaltJunction: THREE.MeshStandardMaterial;
  sidewalkGranite: THREE.MeshStandardMaterial;
  sidewalkRedBrickTrim: THREE.MeshStandardMaterial;
  bridgeGraniteRail: THREE.MeshStandardMaterial;
  walkwayPaver: THREE.MeshStandardMaterial;
  plazaGranite: THREE.MeshStandardMaterial;
  curbStone3D: THREE.MeshStandardMaterial;
  embankmentWall: THREE.MeshStandardMaterial;
  embankmentCoping: THREE.MeshStandardMaterial;
  roadMarking: THREE.MeshStandardMaterial;
  campusGround: THREE.MeshStandardMaterial;
  campusLawn: THREE.MeshStandardMaterial;
  runningTrack: THREE.MeshStandardMaterial;
  soccerTurf: THREE.MeshStandardMaterial;
  basketballCourt: THREE.MeshStandardMaterial;
  tennisCourt: THREE.MeshStandardMaterial;
  curbStone: THREE.MeshStandardMaterial;
  lampPole: THREE.MeshStandardMaterial;
  lampBulb: THREE.MeshStandardMaterial;
  // Materials whose emissiveIntensity scales smoothly with nightFactor (0..1)
  nightEmissiveMaterials: { mat: THREE.MeshStandardMaterial; maxIntensity: number }[];
}

function makeCanvas(w: number, h: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d')!;
  return [c, ctx];
}

function finishTex(
  canvas: HTMLCanvasElement,
  repeatX: number,
  repeatY: number,
  isColor = true,
  anisotropy = 16,
): THREE.CanvasTexture {
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.anisotropy = anisotropy;
  if (isColor) tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

// Seeded deterministic PRNG for rich architectural weathering without random flicker
function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Generates an architectural facade texture set (diffuse + bump + night emissive)
 * with authentic Minnan Jiageng red brick, stone pilasters/spandrels, and recessed glass windows.
 */
function createArchitecturalFacadeTextures(opts: {
  seed: number;
  baseColor: [number, number, number];
  brickMode: boolean;
  stoneBandColor: string;
  cols: number;
  rows: number;
  windowRatioX: number;
  windowRatioY: number;
  glassDayColor: string;
  litProbability: number;
  warmTint: boolean;
  balcony?: boolean;
}) {
  const W = 512;
  const H = 512;
  const rng = mulberry32(opts.seed);
  const [cDiff, dCtx] = makeCanvas(W, H);
  const [cBump, bCtx] = makeCanvas(W, H);
  const [cEmis, eCtx] = makeCanvas(W, H);

  // Base wall
  const [br, bg, bb] = opts.baseColor;
  dCtx.fillStyle = `rgb(${br},${bg},${bb})`;
  dCtx.fillRect(0, 0, W, H);
  bCtx.fillStyle = '#888888';
  bCtx.fillRect(0, 0, W, H);
  eCtx.fillStyle = '#000000';
  eCtx.fillRect(0, 0, W, H);

  // Minnan red brick micro-courses or subtle stone grain
  if (opts.brickMode) {
    const bh = 8;
    const bw = 24;
    for (let y = 0; y < H; y += bh) {
      const offset = ((y / bh) % 2) * (bw * 0.5);
      for (let x = -bw; x < W + bw; x += bw) {
        const v = (rng() - 0.5) * 24;
        dCtx.fillStyle = `rgb(${Math.min(255, Math.max(0, br + v))},${Math.min(255, Math.max(0, bg + v * 0.65))},${Math.min(255, Math.max(0, bb + v * 0.5))})`;
        dCtx.fillRect(x + offset + 1, y + 1, bw - 2, bh - 2);
        const bv = 135 + Math.floor((rng() - 0.5) * 28);
        bCtx.fillStyle = `rgb(${bv},${bv},${bv})`;
        bCtx.fillRect(x + offset + 1, y + 1, bw - 2, bh - 2);
      }
      // Subtle mortar line
      dCtx.fillStyle = 'rgba(218, 206, 192, 0.25)';
      dCtx.fillRect(0, y, W, 1);
    }
  } else {
    // Architectural panel joints / concrete grain
    for (let i = 0; i < 3200; i++) {
      const x = rng() * W;
      const y = rng() * H;
      const a = 0.03 + rng() * 0.05;
      dCtx.fillStyle = rng() > 0.5 ? `rgba(255,255,255,${a})` : `rgba(0,0,0,${a})`;
      dCtx.fillRect(x, y, 3, 2);
    }
  }

  const cellW = W / opts.cols;
  const cellH = H / opts.rows;

  // Horizontal precast white stone floor ledges (Jiageng signature!)
  for (let r = 0; r < opts.rows; r++) {
    const y0 = r * cellH;
    const bandH = Math.max(5, cellH * 0.14);
    dCtx.fillStyle = opts.stoneBandColor;
    dCtx.fillRect(0, y0, W, bandH);
    dCtx.fillStyle = 'rgba(0,0,0,0.22)';
    dCtx.fillRect(0, y0 + bandH, W, 3);
    bCtx.fillStyle = '#e8e8e8';
    bCtx.fillRect(0, y0, W, bandH);
  }

  // Vertical pilasters
  for (let c = 0; c < opts.cols; c++) {
    const x0 = c * cellW;
    const pilW = Math.max(4, cellW * 0.08);
    dCtx.fillStyle = opts.stoneBandColor;
    dCtx.globalAlpha = 0.55;
    dCtx.fillRect(x0, 0, pilW, H);
    dCtx.globalAlpha = 1.0;
    bCtx.fillStyle = '#cccccc';
    bCtx.fillRect(x0, 0, pilW, H);
  }

  // Windows & recessed frames
  for (let r = 0; r < opts.rows; r++) {
    for (let c = 0; c < opts.cols; c++) {
      const wx = c * cellW + cellW * (1 - opts.windowRatioX) * 0.5;
      const wy = r * cellH + cellH * 0.22;
      const ww = cellW * opts.windowRatioX;
      const wh = cellH * opts.windowRatioY;

      // White stone sill & surround
      dCtx.fillStyle = opts.stoneBandColor;
      dCtx.fillRect(wx - 3, wy - 3, ww + 6, wh + 6);

      // Recessed dark window reveal
      const grad = dCtx.createLinearGradient(wx, wy, wx, wy + wh);
      grad.addColorStop(0, '#182838');
      grad.addColorStop(0.45, opts.glassDayColor);
      grad.addColorStop(1, '#1e3242');
      dCtx.fillStyle = grad;
      dCtx.fillRect(wx, wy, ww, wh);

      // Subtle sky reflection streak
      dCtx.fillStyle = 'rgba(210, 232, 250, 0.16)';
      dCtx.beginPath();
      dCtx.moveTo(wx, wy);
      dCtx.lineTo(wx + ww * 0.65, wy);
      dCtx.lineTo(wx + ww * 0.25, wy + wh);
      dCtx.lineTo(wx, wy + wh);
      dCtx.closePath();
      dCtx.fill();

      // Window mullions
      dCtx.fillStyle = '#2d3748';
      dCtx.fillRect(wx + ww * 0.5 - 1, wy, 2, wh);
      dCtx.fillRect(wx, wy + wh * 0.32, ww, 2);

      // Optional dormitory balcony railing
      if (opts.balcony) {
        dCtx.fillStyle = 'rgba(235, 228, 218, 0.85)';
        dCtx.fillRect(wx - 2, wy + wh * 0.66, ww + 4, 3);
        dCtx.fillStyle = 'rgba(40, 46, 54, 0.72)';
        for (let bx = wx; bx < wx + ww; bx += 6) {
          dCtx.fillRect(bx, wy + wh * 0.68, 1.5, wh * 0.34);
        }
      }

      // Bump recess for window
      bCtx.fillStyle = '#282828';
      bCtx.fillRect(wx, wy, ww, wh);

      // Night window illumination
      if (rng() < opts.litProbability) {
        const lum = 0.55 + rng() * 0.45;
        const warm = opts.warmTint || rng() < 0.72;
        if (warm) {
          eCtx.fillStyle = `rgb(${Math.floor(255 * lum)}, ${Math.floor(214 * lum)}, ${Math.floor(138 * lum)})`;
        } else {
          eCtx.fillStyle = `rgb(${Math.floor(205 * lum)}, ${Math.floor(230 * lum)}, ${Math.floor(255 * lum)})`;
        }
        eCtx.fillRect(wx + 2, wy + 2, ww - 4, wh - 4);
        // Darken mullion in emissive
        eCtx.fillStyle = '#101010';
        eCtx.fillRect(wx + ww * 0.5 - 1, wy, 2, wh);
        eCtx.fillRect(wx, wy + wh * 0.32, ww, 2);
      }
    }
  }

  return {
    map: finishTex(cDiff, 1, 1, true),
    bumpMap: finishTex(cBump, 1, 1, false),
    emissiveMap: finishTex(cEmis, 1, 1, true),
  };
}

function createBrickTexture(seed: number, r0: number, g0: number, b0: number, repX: number, repY: number) {
  const [c, ctx] = makeCanvas(256, 256);
  const [cb, bctx] = makeCanvas(256, 256);
  const rng = mulberry32(seed);
  ctx.fillStyle = '#cbbca9';
  ctx.fillRect(0, 0, 256, 256);
  bctx.fillStyle = '#555555';
  bctx.fillRect(0, 0, 256, 256);

  const bh = 12;
  const bw = 32;
  for (let y = 0; y < 256; y += bh) {
    const off = ((y / bh) % 2) * (bw / 2);
    for (let x = -bw; x < 256 + bw; x += bw) {
      const v = (rng() - 0.5) * 28;
      ctx.fillStyle = `rgb(${Math.min(255, Math.max(0, r0 + v))},${Math.min(255, Math.max(0, g0 + v * 0.6))},${Math.min(255, Math.max(0, b0 + v * 0.5))})`;
      ctx.fillRect(x + off + 1.5, y + 1.5, bw - 3, bh - 3);
      const bv = 175 + Math.floor((rng() - 0.5) * 40);
      bctx.fillStyle = `rgb(${bv},${bv},${bv})`;
      bctx.fillRect(x + off + 1.5, y + 1.5, bw - 3, bh - 3);
    }
  }
  return {
    map: finishTex(c, repX, repY, true),
    bumpMap: finishTex(cb, repX, repY, false),
  };
}

function createTerracottaRoofTexture() {
  const [c, ctx] = makeCanvas(256, 256);
  const [cb, bctx] = makeCanvas(256, 256);
  const rng = mulberry32(808);
  ctx.fillStyle = '#8b3224';
  ctx.fillRect(0, 0, 256, 256);
  bctx.fillStyle = '#707070';
  bctx.fillRect(0, 0, 256, 256);

  const ribW = 16;
  for (let x = 0; x < 256; x += ribW) {
    const grad = ctx.createLinearGradient(x, 0, x + ribW, 0);
    grad.addColorStop(0, '#6a2218');
    grad.addColorStop(0.45, '#ad4530');
    grad.addColorStop(0.8, '#933625');
    grad.addColorStop(1, '#5d1d14');
    ctx.fillStyle = grad;
    ctx.fillRect(x, 0, ribW, 256);

    const bgrad = bctx.createLinearGradient(x, 0, x + ribW, 0);
    bgrad.addColorStop(0, '#303030');
    bgrad.addColorStop(0.5, '#f0f0f0');
    bgrad.addColorStop(1, '#303030');
    bctx.fillStyle = bgrad;
    bctx.fillRect(x, 0, ribW, 256);
  }
  // Horizontal tile overlaps
  for (let y = 0; y < 256; y += 24) {
    ctx.fillStyle = 'rgba(30, 10, 6, 0.32)';
    ctx.fillRect(0, y, 256, 3);
    for (let x = 0; x < 256; x += ribW) {
      if (rng() < 0.25) {
        ctx.fillStyle = 'rgba(220, 130, 80, 0.09)';
        ctx.fillRect(x, y, ribW, 24);
      }
    }
  }
  return {
    map: finishTex(c, 4, 4, true),
    bumpMap: finishTex(cb, 4, 4, false),
  };
}

function createGraniteTexture(seed: number, baseHex: string, rep: number) {
  const [c, ctx] = makeCanvas(256, 256);
  const rng = mulberry32(seed);
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 4200; i++) {
    const x = rng() * 256;
    const y = rng() * 256;
    const v = rng() > 0.5 ? 255 : 40;
    ctx.fillStyle = `rgba(${v},${v},${v},${0.04 + rng() * 0.07})`;
    ctx.fillRect(x, y, 2, 2);
  }
  // Subtle ashlar stone block joints
  ctx.strokeStyle = 'rgba(60, 55, 50, 0.18)';
  ctx.lineWidth = 1.5;
  for (let y = 0; y <= 256; y += 64) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(256, y);
    ctx.stroke();
    const off = ((y / 64) % 2) * 64;
    for (let x = off; x <= 256; x += 128) {
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x, y + 64);
      ctx.stroke();
    }
  }
  return finishTex(c, rep, rep, true);
}

// Convert one seamless micro-height field into a tangent normal and correlated
// roughness. Positive canvas Y points down, so the green slope is reversed.
function relief(c: HTMLCanvasElement, height:HTMLCanvasElement, seed:number, aniso:number,
                rough?:HTMLCanvasElement, grain=16, strength=.75) {
  const n=c.width, mask=n-1, rng=mulberry32(seed);
  const [normal,nc]=makeCanvas(n,n);
  const r=rough ?? makeCanvas(n,n)[0];
  const ctx=c.getContext('2d')!, hctx=height.getContext('2d')!, rc=r.getContext('2d')!;
  const albedo=ctx.getImageData(0,0,n,n), depth=hctx.getImageData(0,0,n,n).data;
  const normals=nc.createImageData(n,n), roughness=rc.getImageData(0,0,n,n);
  const dst=normals.data;
  for(let i=0;i<n*n;i++){
    const k=i*4, mineral=(rng()+rng()-1)*grain;
    for(let j=k;j<k+3;j++)albedo.data[j]+=mineral;
    const rv=(rough?roughness.data[k+1]:208+(depth[k]-128)*.34)+mineral*.94;
    roughness.data[k]=roughness.data[k+1]=roughness.data[k+2]=rv;
    roughness.data[k+3]=255;
    depth[k]+=mineral*1.65;
  }
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const k=4*(y*n+x);
    const dx=(depth[4*(y*n+((x-1)&mask))]-depth[4*(y*n+((x+1)&mask))])*strength;
    const dy=(depth[4*(((y+1)&mask)*n+x)]-depth[4*(((y-1)&mask)*n+x)])*strength;
    const scale=127/Math.sqrt(dx*dx+dy*dy+16384);
    dst[k]=128+dx*scale; dst[k+1]=128+dy*scale; dst[k+2]=128+128*scale; dst[k+3]=255;
  }
  ctx.putImageData(albedo,0,0); nc.putImageData(normals,0,0); rc.putImageData(roughness,0,0);
  return {map:finishTex(c,1,1,true,aniso),normalMap:finishTex(normal,1,1,false,Math.min(4,aniso)),
    roughnessMap:finishTex(r,1,1,false,Math.min(4,aniso))};
}

function granitePavers(seed:number,rgb:number[],cols:number,rows:number,aniso:number) {
  const n=rows>10?1024:512, rng=mulberry32(seed);
  const [c,ctx]=makeCanvas(n,n),[h,b]=makeCanvas(n,n),[r,rc]=makeCanvas(n,n);
  ctx.fillStyle='#68635c'; b.fillStyle='#343434'; rc.fillStyle='#eeeeee';
  for(const g of [ctx,b,rc]) g.fillRect(0,0,n,n);
  const w=n/cols,d=n/rows,joint=rows>10?1.65:2.6;
  for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){
    const warm=rng()-.5, v=(rng()-.5)*31;
    ctx.fillStyle='rgb('+[rgb[0]+v+warm*18,rgb[1]+v+warm*4,rgb[2]+v-warm*16].map(Math.round).join(',')+')';
    b.fillStyle='rgb('+Math.round(157+rng()*23)+',0,0)';
    rc.fillStyle='rgb(0,'+Math.round(170+rng()*63)+',0)';
    const left=(x+.5*(y%2))*w;
    for(const g of [ctx,b,rc]){
      g.fillRect(left+joint*.5,y*d+joint*.5,w-joint,d-joint);
      if(left+w>n)g.fillRect(left-n+joint*.5,y*d+joint*.5,w-joint,d-joint);
    }
  }
  return relief(c,h,seed+1,aniso,r,26,.69);
}

function createAsphaltPBR(
  style: 'boulevard' | 'municipal' | 'campus_main' | 'campus_branch' | 'plain',
  aniso: number,
) {
  const S = 1024;
  const [c, ctx] = makeCanvas(S, S);
  const [cr, rctx] = makeCanvas(S, S);
  const [cb, bctx] = makeCanvas(S, S);
  const seed =
    style === 'boulevard'
      ? 901
      : style === 'municipal'
        ? 902
        : style === 'campus_main'
          ? 903
          : style === 'campus_branch'
            ? 904
            : 905;
  const rng = mulberry32(seed);

  // Authentic Xiamen weathered cool charcoal asphalt (matches ground photos 03/06/07/01!)
  const baseRgb: [number, number, number] =
    style === 'campus_branch'
      ? [76, 79, 84]
      : style === 'campus_main' || style === 'plain'
        ? [76, 79, 84]
        : [70, 73, 78];

  ctx.fillStyle = `rgb(${baseRgb[0]},${baseRgb[1]},${baseRgb[2]})`;
  ctx.fillRect(0, 0, S, S);
  rctx.fillStyle = 'rgb(228,228,228)'; // ~0.89 matte asphalt roughness
  rctx.fillRect(0, 0, S, S);
  bctx.fillStyle = 'rgb(128,128,128)';
  bctx.fillRect(0, 0, S, S);

  // 1. Subtle large-scale weathering / resurfaced blotches (zero repetitive grid!)
  for (let i = 0; i < 65; i++) {
    const x = rng() * S;
    const y = rng() * S;
    const rad = 60 + rng() * 160;
    const g = ctx.createRadialGradient(x, y, 8, x, y, rad);
    const delta = rng() > 0.5 ? 'rgba(132,136,142,0.08)' : 'rgba(56,60,66,0.09)';
    g.addColorStop(0, delta);
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(x, y, rad, 0, Math.PI * 2);
    ctx.fill();
  }

  // 2. Longitudinal subtle wheel-path darkening & smooth polish along vehicle lanes
  if (style !== 'plain') {
    const tracks =
      style === 'boulevard'
        ? [170, 320, 512, 690, 850]
        : style === 'municipal'
          ? [175, 360, 664, 850]
          : [256, 368, 656, 768];
    for (const tx of tracks) {
      const grad = ctx.createLinearGradient(tx - 65, 0, tx + 65, 0);
      grad.addColorStop(0, 'rgba(54,58,63,0)');
      grad.addColorStop(0.5, 'rgba(54,58,63,0.16)');
      grad.addColorStop(1, 'rgba(54,58,63,0)');
      ctx.fillStyle = grad;
      ctx.fillRect(tx - 65, 0, 130, S);

      // Slightly smoother roughness in tire tracks (0.76 vs 0.90)
      const rgrad = rctx.createLinearGradient(tx - 60, 0, tx + 60, 0);
      rgrad.addColorStop(0, 'rgba(195,195,195,0)');
      rgrad.addColorStop(0.5, 'rgba(182,182,182,0.55)');
      rgrad.addColorStop(1, 'rgba(195,195,195,0)');
      rctx.fillStyle = rgrad;
      rctx.fillRect(tx - 60, 0, 120, S);
    }
  }

  // 3. Fine crushed granite stone aggregate grain (salt-and-pepper real asphalt micro-texture!)
  for (let i = 0; i < 42000; i++) {
    const x = rng() * S;
    const y = rng() * S;
    const sz = rng() < 0.72 ? 2 : 3;
    const v = (rng() - 0.48) * 44;
    const rr = Math.min(255, Math.max(0, baseRgb[0] + v));
    const gg = Math.min(255, Math.max(0, baseRgb[1] + v));
    const bb = Math.min(255, Math.max(0, baseRgb[2] + v * 0.95));
    ctx.fillStyle = `rgba(${rr | 0},${gg | 0},${bb | 0},0.42)`;
    ctx.fillRect(x, y, sz, sz);

    if (i < 22000) {
      const bv = Math.min(255, Math.max(0, 128 + v * 2.2)) | 0;
      bctx.fillStyle = `rgb(${bv},${bv},${bv})`;
      bctx.fillRect(x, y, sz, sz);
    }
  }

  // Gutter shading is measured in metres in the ribbon shader.
  // 5. Authentic weathered road markings (ONLY where real HQU roads have them!)
  if (style === 'boulevard') {
    ctx.fillStyle = 'rgba(220, 218, 210, 0.72)';
    ctx.fillRect(36, 0, 12, S);
    ctx.fillRect(S - 48, 0, 12, S);
    for (let y = 48; y < S; y += 256) {
      ctx.fillRect(342, y, 11, 112);
      ctx.fillRect(670, y, 11, 112);
    }
  } else if (style === 'municipal') {
    ctx.fillStyle = 'rgba(207, 160, 58, 0.86)';
    ctx.fillRect(496, 0, 12, S);
    ctx.fillRect(516, 0, 12, S);
    ctx.fillStyle = 'rgba(220, 218, 210, 0.65)';
    ctx.fillRect(34, 0, 10, S);
    ctx.fillRect(S - 44, 0, 10, S);
    for (let y = 52; y < S; y += 256) {
      ctx.fillRect(262, y, 10, 104);
      ctx.fillRect(752, y, 10, 104);
    }
  } else if (style === 'campus_main') {
    // Real HQU campus main avenue (matches ground photos 03, 06, 07):
    // warm ochre-yellow dashed center divider baked in texture;
    // solid white edge lines are emitted procedurally per-side along surviving curb runs
    // so they remain 100% continuous on T-junction through-sides and break cleanly at branch mouths!
    ctx.fillStyle = 'rgba(207, 160, 58, 0.84)';
    for (let y = 56; y < S; y += 256) {
      ctx.fillRect(505, y, 14, 128);
    }
    // Make painted stripes slightly smoother in roughness map
    rctx.fillStyle = 'rgb(185,185,185)';
    for (let y = 56; y < S; y += 256) {
      rctx.fillRect(505, y, 14, 128);
    }
  }

  // Worn pigment, aggregate bleed and fine meandering hairline cracks.
  ctx.fillStyle='rgba(79,74,68,.35)';
  for(let i=0;i<12500;i++)ctx.fillRect(rng()*S,rng()*S,1+rng()*1.7,1.5);
  for(let i=0;i<6;i++){
    let x=100+rng()*800,y=80+rng()*670;
    const drift=rng()-.5;
    ctx.beginPath();ctx.moveTo(x,y);
    for(let j=0;j<36;j++)ctx.lineTo(x+=drift*5+(rng()-.5)*8,y+=rng()*5);
    ctx.strokeStyle='rgba(36,31,27,.48)';ctx.lineWidth=.94;ctx.stroke();
  }
  return relief(c,cb,seed+35,aniso,cr,31,.51);
}

function createEmbankmentMasonryPBR(aniso: number) {
  const S = 512;
  const [c, ctx] = makeCanvas(S, S);
  const [cb, bctx] = makeCanvas(S, S);
  const rng = mulberry32(731);

  // Dark mortar base
  ctx.fillStyle = '#5a5853';
  ctx.fillRect(0, 0, S, S);
  bctx.fillStyle = '#383838';
  bctx.fillRect(0, 0, S, S);

  // 5 horizontal ashlar granite stone courses (V=0 bottom underwater -> V=1 top under coping)
  const rows = 5;
  const cols = 4;
  const rh = S / rows;
  const cw = S / cols;
  for (let r = 0; r < rows; r++) {
    const off = (r % 2) * (cw * 0.5);
    for (let col = -1; col <= cols; col++) {
      const x = col * cw + off;
      const y = r * rh;
      const v = (rng() - 0.5) * 24;
      const br = Math.min(255, Math.max(0, 174 + v)) | 0;
      const bg = Math.min(255, Math.max(0, 170 + v * 0.96)) | 0;
      const bb = Math.min(255, Math.max(0, 161 + v * 0.92)) | 0;
      ctx.fillStyle = `rgb(${br},${bg},${bb})`;
      ctx.fillRect(x + 3, y + 3, cw - 6, rh - 6);

      const bv = (182 + (rng() - 0.5) * 32) | 0;
      bctx.fillStyle = `rgb(${bv},${bv},${bv})`;
      bctx.fillRect(x + 3, y + 3, cw - 6, rh - 6);
    }
  }

  // Granite mineral fleck & subtle weathering streaks
  for (let i = 0; i < 14000; i++) {
    const x = rng() * S;
    const y = rng() * S;
    ctx.fillStyle = rng() > 0.5 ? 'rgba(248,244,236,0.10)' : 'rgba(42,40,36,0.14)';
    ctx.fillRect(x, y, 2, 2);
  }

  // Top coping overhang cast shadow band (y=0..48 in canvas = top of wall right under coping slab)
  const topShadow = ctx.createLinearGradient(0, 0, 0, 56);
  topShadow.addColorStop(0, 'rgba(28,30,28,0.52)');
  topShadow.addColorStop(1, 'rgba(28,30,28,0.0)');
  ctx.fillStyle = topShadow;
  ctx.fillRect(0, 0, S, 56);

  // Authentic damp algae-olive wet waterline staining in lower half (canvas y=195..512 covers -0.68m waterline & submerged zone!)
  const wetGrad = ctx.createLinearGradient(0, 170, 0, S);
  wetGrad.addColorStop(0, 'rgba(34,44,34,0.0)');
  wetGrad.addColorStop(0.28, 'rgba(32,42,32,0.48)');
  wetGrad.addColorStop(0.55, 'rgba(24,36,28,0.68)');
  wetGrad.addColorStop(1, 'rgba(16,26,22,0.82)');
  ctx.fillStyle = wetGrad;
  ctx.fillRect(0, 170, S, S - 170);

  return relief(c,cb,734,aniso,undefined,28,.76);
}

/**
 * 3D Granite Curbstone & Coping Stone Texture (clean 1m block joints + subtle beveled stone grain)
 */
function createGraniteBlockTrimTex(seed: number, baseRgb: [number, number, number], aniso: number) {
  const S = 256;
  const [c, ctx] = makeCanvas(S, S);
  const rng = mulberry32(seed);
  ctx.fillStyle = `rgb(${baseRgb[0]},${baseRgb[1]},${baseRgb[2]})`;
  ctx.fillRect(0, 0, S, S);
  for (let i = 0; i < 6500; i++) {
    const v = (rng() - 0.5) * 28;
    const rr = Math.min(255, Math.max(0, baseRgb[0] + v)) | 0;
    const gg = Math.min(255, Math.max(0, baseRgb[1] + v)) | 0;
    const bb = Math.min(255, Math.max(0, baseRgb[2] + v)) | 0;
    ctx.fillStyle = `rgba(${rr},${gg},${bb},0.35)`;
    ctx.fillRect(rng() * S, rng() * S, 2, 2);
  }
  // Crisp stone block joints every 64px along V (1m real spacing)
  ctx.fillStyle = 'rgba(54, 52, 48, 0.36)';
  for (let y = 0; y < S; y += 64) {
    ctx.fillRect(0, y, S, 2);
  }
  return relief(c,c,seed+5,aniso,undefined,24,.68);
}

/**
 * Low-saturation architectural-viz matte campus grass/ground texture (1024x1024, zero bright plastic green!)
 */
function createGrassTexture(seed: number, rich: boolean, aniso: number) {
  const S = 512;
  const [c, ctx] = makeCanvas(S, S);
  const rng = mulberry32(seed);
  // Natural muted Xiamen olive-sage architectural turf (matches 8K drone aerials!)
  ctx.fillStyle = rich ? '#435938' : '#4d5f41';
  ctx.fillRect(0, 0, S, S);

  // Broad tones come from non-aligned world-space samples.
  // Fine matte earth & grass micro-grain (repeat=1,1; world tiling controlled cleanly by uvScale + macro breakup!)
  for (let i = 0; i < 16000; i++) {
    const x = rng() * S;
    const y = rng() * S;
    ctx.fillStyle = rng() > 0.5 ? 'rgba(148,158,118,0.10)' : 'rgba(54,66,44,0.10)';
    ctx.fillRect(x, y, 2, 2);
  }
  for(let i=0;i<26000;i++){
    const x=rng()*S,y=rng()*S;
    ctx.strokeStyle=rng()>.5?'rgba(199,187,98,.31)':'rgba(26,53,23,.45)';
    ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+(rng()-.5)*5,y-1-rng()*4);ctx.stroke();
  }
  return relief(c,c,seed+7,aniso,undefined,33,.85);
}

export function applyWorldTerrainBreakup(mat:THREE.MeshStandardMaterial) {
  if (mat.map) surfaceDetail(mat,'lawn');
}

function createTurfTexture() {
  const [c, ctx] = makeCanvas(256, 256);
  for (let y = 0; y < 256; y += 32) {
    ctx.fillStyle = (y / 32) % 2 === 0 ? '#387539' : '#438544';
    ctx.fillRect(0, y, 256, 32);
  }
  // White pitch markings hint
  ctx.strokeStyle = 'rgba(245,250,245,0.45)';
  ctx.lineWidth = 2;
  ctx.strokeRect(4, 4, 248, 248);
  return finishTex(c, 1, 1, true);
}

function createTrackTexture() {
  const [c, ctx] = makeCanvas(256, 256);
  const rng = mulberry32(414);
  ctx.fillStyle = '#9c3c32';
  ctx.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 4000; i++) {
    ctx.fillStyle = rng() > 0.5 ? 'rgba(255,210,190,0.08)' : 'rgba(50,15,12,0.12)';
    ctx.fillRect(rng() * 256, rng() * 256, 2, 2);
  }
  ctx.fillStyle = 'rgba(245,245,245,0.65)';
  for (let x = 24; x < 256; x += 32) {
    ctx.fillRect(x, 0, 2, 256);
  }
  return finishTex(c, 3, 3, true);
}

/** Eight metre stone samples. Colour and relief share the same mortar joints. */
function siteFinishes(aniso: number): CampusMaterials['site'] {
  const rng = mulberry32(19092);
  const clay = new URLSearchParams(location.search).get('campus') === 'v4_clay';
  const make = (kind: SiteFinish, rgb: number[], cols: number, rows: number) => {
    const offset = kind === 'basalt' ? 1.21 : 1.6;
    const mat = new THREE.MeshStandardMaterial({
      color: clay ? (kind === 'basalt' ? 0xb3bdc5 : 0xd4d9de) : 0xffffff,
      roughness: kind === 'teak' ? .74 : .86, polygonOffset: true,
      polygonOffsetFactor: offset, polygonOffsetUnits: offset,
    });
    if (clay) return mat;
    if (kind==='bond'||kind==='slab'||kind==='basalt') {
      Object.assign(mat,granitePavers(323+cols,rgb,cols,rows,aniso));
      surfaceDetail(mat,'stone');
      return mat;
    }
    const size = 512;
    const [map,c] = makeCanvas(size,size);
    const [height,h] = makeCanvas(size,size);
    c.fillStyle = kind === 'teak' ? '#563c2c' : '#86847d';
    h.fillStyle = '#5a5a5a';
    for (const ctx of [c,h]) ctx.fillRect(0,0,size,size);
    const w = size / cols, d = size / rows;
    for (let j=0; j<rows; j++) for (let i=-1; i<cols; i++) {
      const x = (i + (j%2 ? .5 : 0))*w, y=j*d;
      const v = (rng()-.5)*(kind==='teak'?35:13);
      c.fillStyle = 'rgb('+rgb.map(k=>Math.round(k+v)).join(',')+')';
      h.fillStyle = '#b9b9b9';
      if (kind==='pebble') {
        const angle = rng()*Math.PI, rx=w*(.35+.18*rng()), ry=d*(.27+.17*rng());
        for (const ctx of [c,h]) {
          ctx.beginPath(); ctx.ellipse(x+w*.5,y+d*.5,rx,ry,angle,0,Math.PI*2); ctx.fill();
        }
      } else {
        for (const ctx of [c,h]) ctx.fillRect(x+.45,y+.45,w-.9,d-.9);
      }
    }
    for (let k=0;k<24000;k++) {
      const x=rng()*size,y=rng()*size;
      c.fillStyle=rng()>.5?'rgba(255,250,230,.12)':'rgba(28,20,18,.12)';
      c.fillRect(x,y,kind==='teak'?rng()*23:1.3,kind==='teak' ? .65 : 1.3);
    }
    Object.assign(mat,relief(map,height,591,aniso,undefined,16,kind==='pebble'?.85:.5));
    surfaceDetail(mat,'stone');
    return mat;
  };
  return {
    bond:make('bond',[156,155,151],12,24), slab:make('slab',[175,172,166],9,12),
    parking:make('parking',[146,146,141],2,2), basalt:make('basalt',[115,113,106],4,8),
    teak:make('teak',[173,133,91],1,1), pebble:make('pebble',[146,136,119],19,20),
  };
}

export function createCampusMaterials(maxAnisotropy = 16): CampusMaterials {
  const aniso = Math.min(16, Math.max(1, maxAnisotropy));
  const nightEmissiveMaterials: { mat: THREE.MeshStandardMaterial; maxIntensity: number }[] = [];

  // 1. Jiageng Academic Building (C-G区教学楼, 泛华科技大楼, 机电信息实验大楼)
  const acadTex = createArchitecturalFacadeTextures({
    seed: 101,
    baseColor: [158, 68, 54], // Authentic HQU Minnan red brick
    brickMode: true,
    stoneBandColor: '#e5ddd0',
    cols: 6,
    rows: 5,
    windowRatioX: 0.66,
    windowRatioY: 0.54,
    glassDayColor: '#365872',
    litProbability: 0.52,
    warmTint: false,
  });
  const jiagengAcademic = new THREE.MeshStandardMaterial({
    map: acadTex.map,
    bumpMap: acadTex.bumpMap,
    bumpScale: 0.14,
    emissive: new THREE.Color('#ffdfb0'),
    emissiveMap: acadTex.emissiveMap,
    emissiveIntensity: 0.0,
    roughness: 0.72,
    metalness: 0.08,
  });
  nightEmissiveMaterials.push({ mat: jiagengAcademic, maxIntensity: 1.35 });

  // 2. Zheng Nianjin Library (grand stone & deep red brick facade + tall glowing reading windows)
  const libTex = createArchitecturalFacadeTextures({
    seed: 202,
    baseColor: [148, 58, 46],
    brickMode: true,
    stoneBandColor: '#ede6d8',
    cols: 5,
    rows: 4,
    windowRatioX: 0.74,
    windowRatioY: 0.62,
    glassDayColor: '#2d4f6a',
    litProbability: 0.78,
    warmTint: true,
  });
  const jiagengLibrary = new THREE.MeshStandardMaterial({
    map: libTex.map,
    bumpMap: libTex.bumpMap,
    bumpScale: 0.16,
    emissive: new THREE.Color('#ffe0a3'),
    emissiveMap: libTex.emissiveMap,
    emissiveIntensity: 0.0,
    roughness: 0.65,
    metalness: 0.12,
  });
  nightEmissiveMaterials.push({ mat: jiagengLibrary, maxIntensity: 1.65 });

  // 3. Dormitories (凤凰苑 / 刺桐苑 / 紫荆苑 / 梅苑) with balconies & warm evening windows
  const dormTex = createArchitecturalFacadeTextures({
    seed: 303,
    baseColor: [176, 94, 72],
    brickMode: true,
    stoneBandColor: '#eae2d6',
    cols: 6,
    rows: 6,
    windowRatioX: 0.68,
    windowRatioY: 0.58,
    glassDayColor: '#3a5469',
    litProbability: 0.64,
    warmTint: true,
    balcony: true,
  });
  const jiagengDorm = new THREE.MeshStandardMaterial({
    map: dormTex.map,
    bumpMap: dormTex.bumpMap,
    bumpScale: 0.15,
    emissive: new THREE.Color('#ffcf86'),
    emissiveMap: dormTex.emissiveMap,
    emissiveIntensity: 0.0,
    roughness: 0.76,
    metalness: 0.05,
  });
  nightEmissiveMaterials.push({ mat: jiagengDorm, maxIntensity: 1.55 });

  // 4. 26-Story Admin & R&D Tower (A区 行政研发大楼): modern glass curtain wall + granite piers
  const towerTex = createArchitecturalFacadeTextures({
    seed: 404,
    baseColor: [216, 208, 196],
    brickMode: false,
    stoneBandColor: '#dcd3c4',
    cols: 8,
    rows: 10,
    windowRatioX: 0.78,
    windowRatioY: 0.66,
    glassDayColor: '#2c5475',
    litProbability: 0.56,
    warmTint: false,
  });
  const adminTower = new THREE.MeshStandardMaterial({
    map: towerTex.map,
    bumpMap: towerTex.bumpMap,
    bumpScale: 0.12,
    emissive: new THREE.Color('#ffe4b8'),
    emissiveMap: towerTex.emissiveMap,
    emissiveIntensity: 0.0,
    roughness: 0.34,
    metalness: 0.36,
  });
  nightEmissiveMaterials.push({ mat: adminTower, maxIntensity: 1.75 });

  // 5. Surrounding Xiamen Jimei city buildings (realistic subtle light concrete + glass)
  const cityTex = createArchitecturalFacadeTextures({
    seed: 505,
    baseColor: [188, 184, 178],
    brickMode: false,
    stoneBandColor: '#d2cec8',
    cols: 6,
    rows: 8,
    windowRatioX: 0.64,
    windowRatioY: 0.54,
    glassDayColor: '#435b70',
    litProbability: 0.42,
    warmTint: true,
  });
  const cityBuilding = new THREE.MeshStandardMaterial({
    map: cityTex.map,
    bumpMap: cityTex.bumpMap,
    bumpScale: 0.08,
    emissive: new THREE.Color('#ffdca4'),
    emissiveMap: cityTex.emissiveMap,
    emissiveIntensity: 0.0,
    roughness: 0.78,
    metalness: 0.1,
  });
  nightEmissiveMaterials.push({ mat: cityBuilding, maxIntensity: 1.15 });

  const redBrick = createBrickTexture(606, 154, 62, 48, 3, 2);
  const redBrickTrim = new THREE.MeshStandardMaterial({
    map: redBrick.map,
    bumpMap: redBrick.bumpMap,
    bumpScale: 0.16,
    roughness: 0.82,
    metalness: 0.04,
  });

  const whiteGranite = new THREE.MeshStandardMaterial({
    map: createGraniteTexture(701, '#e6dfd3', 2),
    roughness: 0.68,
    metalness: 0.06,
  });

  const corridorWall = new THREE.MeshStandardMaterial({
    map: createGraniteTexture(702, '#eee8dc', 4),
    roughness: 0.62,
    metalness: 0.06,
  });

  const darkGranite = new THREE.MeshStandardMaterial({
    map: createGraniteTexture(703, '#4c4f54', 2),
    roughness: 0.55,
    metalness: 0.14,
  });

  const roofTex = createTerracottaRoofTexture();
  const terracottaRoof = new THREE.MeshStandardMaterial({
    map: roofTex.map,
    bumpMap: roofTex.bumpMap,
    bumpScale: 0.22,
    roughness: 0.74,
    metalness: 0.06,
  });

  const modernRoof = new THREE.MeshStandardMaterial({
    color: '#6b7075',
    roughness: 0.85,
    metalness: 0.08,
  });

  const glassCanopy = new THREE.MeshPhysicalMaterial({
    color: '#8cc2dc',
    roughness: 0.12,
    metalness: 0.15,
    transmission: 0.45,
    transparent: true,
    opacity: 0.78,
  });

  const goldSign = new THREE.MeshStandardMaterial({
    color: '#e5b95c',
    emissive: new THREE.Color('#c88a28'),
    emissiveIntensity: 0.2,
    roughness: 0.28,
    metalness: 0.82,
  });
  nightEmissiveMaterials.push({ mat: goldSign, maxIntensity: 0.95 });

  const pbrCampusMain = createAsphaltPBR('campus_main', aniso);
  const asphaltCampus = new THREE.MeshStandardMaterial({
    polygonOffset: true, polygonOffsetFactor: .35, polygonOffsetUnits: .35,
    ...pbrCampusMain,
    roughness: 0.92,
    metalness: 0.03,
  });

  const pbrCampusBranch = createAsphaltPBR('campus_branch', aniso);
  const asphaltCampusBranch = new THREE.MeshStandardMaterial({
    polygonOffset: true, polygonOffsetFactor: .45, polygonOffsetUnits: .45,
    ...pbrCampusBranch,
    roughness: 0.93,
    metalness: 0.02,
  });

  const pbrJimei = createAsphaltPBR('boulevard', aniso);
  const asphaltJimei = new THREE.MeshStandardMaterial({
    ...pbrJimei,
    roughness: 0.90,
    metalness: 0.04,
  });

  const pbrMunicipal = createAsphaltPBR('municipal', aniso);
  const asphaltMunicipal = new THREE.MeshStandardMaterial({
    ...pbrMunicipal,
    roughness: 0.91,
    metalness: 0.03,
  });

  const pbrJunction = createAsphaltPBR('plain', aniso);
  const asphaltJunction = new THREE.MeshStandardMaterial({
    ...pbrJunction,
    roughness: 0.92,
    metalness: 0.03,
    polygonOffset: true,
    polygonOffsetFactor: 0.14,
    polygonOffsetUnits: 0.14,
  });

  // V7.3 High-res Fujian Granite Square-Paver Sidewalks (distinctly warm light-gray stone!)
  const pbrSidewalk = granitePavers(704,[171,169,163],4,6,aniso);
  const sidewalkGranite = new THREE.MeshStandardMaterial({
    ...pbrSidewalk,
    roughness: 0.86,
    metalness: 0.02,
    polygonOffset: true,
    polygonOffsetFactor: 1,
    polygonOffsetUnits: 1,
  });

  // V7.3 Restrained Muted Minnan Terracotta Red-Brick Edge Trim (Tier 1 campus_main ONLY — earthy clay, ZERO neon red!)
  const createCurbBrickTex = () => {
    const [c, ctx] = makeCanvas(256, 256);
    const rng = mulberry32(717);
    ctx.fillStyle = '#8b4d3f';
    ctx.fillRect(0, 0, 256, 256);
    // Running-bond muted terracotta pavers with subtle earthy variation
    const bh = 32;
    const bw = 64;
    for (let y = 0; y < 256; y += bh) {
      const off = ((y / bh) % 2) * (bw * 0.5);
      for (let x = -bw; x < 256 + bw; x += bw) {
        const v = (rng() - 0.5) * 20;
        const rr = Math.min(255, Math.max(0, 142 + v)) | 0;
        const gg = Math.min(255, Math.max(0, 78 + v * 0.55)) | 0;
        const bb = Math.min(255, Math.max(0, 64 + v * 0.45)) | 0;
        ctx.fillStyle = `rgb(${rr},${gg},${bb})`;
        ctx.fillRect(x + off + 1.5, y + 1.5, bw - 3, bh - 3);
      }
    }
    for (let i = 0; i < 3200; i++) {
      ctx.fillStyle = rng() > 0.5 ? 'rgba(218,195,180,0.08)' : 'rgba(54,28,22,0.12)';
      ctx.fillRect(rng() * 256, rng() * 256, 2, 2);
    }
    return finishTex(c, 1, 1, true, aniso);
  };
  const sidewalkRedBrickTrim = new THREE.MeshStandardMaterial({
    map: createCurbBrickTex(),
    roughness: 0.88,
    metalness: 0.01,
    polygonOffset: true,
    polygonOffsetFactor: 0.6,
    polygonOffsetUnits: 0.6,
  });

  // V6.5 Campus Stone Bridge Light-Gray Fujian Granite Balustrade (square pillars + double rails, 07 photo)
  const bridgeGraniteRail = new THREE.MeshStandardMaterial({
    map: createGraniteTexture(719, '#d6d4ce', 2),
    roughness: 0.76,
    metalness: 0.03,
  });

  // V7.3 Tier 3 Pedestrian Walkways & Lakeside Promenades (warm pale Fujian granite pavers, ZERO black asphalt!)
  const pbrWalkway = granitePavers(705,[177,172,162],4,6,aniso);
  const walkwayPaver = new THREE.MeshStandardMaterial({
    ...pbrWalkway,
    roughness: 0.85,
    metalness: 0.02,
    polygonOffset: true,
    polygonOffsetFactor: 0.9,
    polygonOffsetUnits: 0.9,
  });

  const plazaGranite = new THREE.MeshStandardMaterial({
    ...granitePavers(706,[174,169,157],12,24,aniso),
    roughness: 0.72,
    metalness: 0.04,
    polygonOffset: true,
    polygonOffsetFactor: 0.5,
    polygonOffsetUnits: 0.5,
  });

  // V7.3 True 3D Raised Granite Curbstone (立缘石)
  const curbStone3D = new THREE.MeshStandardMaterial({
    ...createGraniteBlockTrimTex(723, [156, 151, 143], aniso),
    roughness: 0.78,
    metalness: 0.02,
  });

  // V7.3 Sunken River & Lake 3D Granite Ashlar Masonry Embankment Wall (with damp waterline!)
  const pbrEmbankment = createEmbankmentMasonryPBR(aniso);
  const embankmentWall = new THREE.MeshStandardMaterial({
    ...pbrEmbankment,
    roughness: 0.86,
    metalness: 0.02,
  });

  // V7.3 Sunken River & Lake 3D Granite Coping Stone Slab (压顶石板)
  const embankmentCoping = new THREE.MeshStandardMaterial({
    ...createGraniteBlockTrimTex(729, [159, 157, 149], aniso),
    roughness: 0.76,
    metalness: 0.03,
  });

  // V7.3 Crisp Thermoplastic Crosswalk & Stop-Line Decal Material
  const roadMarking = new THREE.MeshStandardMaterial({
    color: '#dcdad2',
    roughness: 0.74,
    metalness: 0.01,
    polygonOffset: true,
    polygonOffsetFactor: 0.08,
    polygonOffsetUnits: 0.08,
  });

  const campusGround = new THREE.MeshStandardMaterial({
    ...createGrassTexture(801, false, aniso),
    roughness: 0.96,
    metalness: 0.0,
    polygonOffset: true,
    polygonOffsetFactor: 3,
    polygonOffsetUnits: 3,
  });
  applyWorldTerrainBreakup(campusGround);

  const campusLawn = new THREE.MeshStandardMaterial({
    ...createGrassTexture(802, true, aniso),
    roughness: 0.95,
    metalness: 0.0,
    polygonOffset: true,
    polygonOffsetFactor: 2,
    polygonOffsetUnits: 2,
  });
  applyWorldTerrainBreakup(campusLawn);

  for(const mat of [asphaltCampus,asphaltCampusBranch,asphaltJimei,asphaltMunicipal]) surfaceDetail(mat,'ribbon');
  surfaceDetail(asphaltJunction,'asphalt');
  surfaceDetail(roadMarking,'paint');
  surfaceDetail(embankmentWall,'bank');
  for(const mat of [sidewalkGranite,walkwayPaver,plazaGranite,curbStone3D,embankmentCoping,bridgeGraniteRail]) surfaceDetail(mat,'stone');

  const runningTrack = new THREE.MeshStandardMaterial({
    map: createTrackTexture(),
    roughness: 0.85,
    metalness: 0.02,
    polygonOffset: true,
    polygonOffsetFactor: 1.5,
    polygonOffsetUnits: 1.5,
  });

  const soccerTurf = new THREE.MeshStandardMaterial({
    map: createTurfTexture(),
    roughness: 0.9,
    metalness: 0.0,
    polygonOffset: true,
    polygonOffsetFactor: 1.25,
    polygonOffsetUnits: 1.25,
  });

  const basketballCourt = new THREE.MeshStandardMaterial({
    color: '#2c5b6e',
    roughness: 0.8,
    metalness: 0.04,
    polygonOffset: true,
    polygonOffsetFactor: 1.25,
    polygonOffsetUnits: 1.25,
  });

  const tennisCourt = new THREE.MeshStandardMaterial({
    color: '#256b58',
    roughness: 0.82,
    metalness: 0.03,
    polygonOffset: true,
    polygonOffsetFactor: 1.25,
    polygonOffsetUnits: 1.25,
  });

  const curbStone = new THREE.MeshStandardMaterial({
    color: '#8f8c84',
    roughness: 0.86,
    polygonOffset: true,
    polygonOffsetFactor: 0.5,
    polygonOffsetUnits: 0.5,
  });

  const lampPole = new THREE.MeshStandardMaterial({
    color: '#2f353b',
    roughness: 0.45,
    metalness: 0.72,
  });

  const lampBulb = new THREE.MeshStandardMaterial({
    color: '#fff6de',
    emissive: new THREE.Color('#ffcf78'),
    emissiveIntensity: 0.1,
    roughness: 0.2,
  });
  nightEmissiveMaterials.push({ mat: lampBulb, maxIntensity: 3.2 });

  return {
    site: siteFinishes(aniso),
    jiagengAcademic,
    jiagengLibrary,
    jiagengDorm,
    adminTower,
    corridorWall,
    cityBuilding,
    redBrickTrim,
    whiteGranite,
    darkGranite,
    terracottaRoof,
    modernRoof,
    glassCanopy,
    goldSign,
    asphaltCampus,
    asphaltCampusBranch,
    asphaltJimei,
    asphaltMunicipal,
    asphaltJunction,
    sidewalkGranite,
    sidewalkRedBrickTrim,
    bridgeGraniteRail,
    walkwayPaver,
    plazaGranite,
    curbStone3D,
    embankmentWall,
    embankmentCoping,
    roadMarking,
    campusGround,
    campusLawn,
    runningTrack,
    soccerTurf,
    basketballCourt,
    tennisCourt,
    curbStone,
    lampPole,
    lampBulb,
    nightEmissiveMaterials,
  };
}
