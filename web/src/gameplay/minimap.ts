import type { CampusData } from '../types';

export class CampusMinimap {
  private canvas: HTMLCanvasElement;
  private ctx: CanvasRenderingContext2D;
  private bgCanvas: HTMLCanvasElement;
  private data: CampusData;
  private readonly range = 660; // World meters half-span mapped to minimap

  constructor(
    canvas: HTMLCanvasElement,
    data: CampusData,
    onClickWorld: (x: number, z: number) => void,
  ) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d')!;
    this.data = data;
    this.bgCanvas = document.createElement('canvas');
    this.bgCanvas.width = canvas.width;
    this.bgCanvas.height = canvas.height;

    this.bakeStaticMap();

    canvas.addEventListener('click', (e) => {
      const rect = canvas.getBoundingClientRect();
      const nx = (e.clientX - rect.left) / rect.width;
      const nz = (e.clientY - rect.top) / rect.height;
      const wx = (nx * 2 - 1) * this.range;
      const wz = (nz * 2 - 1) * this.range;
      onClickWorld(wx, wz);
    });
  }

  private toPx(x: number, z: number): [number, number] {
    const w = this.bgCanvas.width;
    const h = this.bgCanvas.height;
    return [((x / this.range) * 0.5 + 0.5) * w, ((z / this.range) * 0.5 + 0.5) * h];
  }

  private drawPoly(ctx: CanvasRenderingContext2D, pts: [number, number][]) {
    if (pts.length < 3) return;
    ctx.beginPath();
    const [x0, y0] = this.toPx(pts[0][0], pts[0][1]);
    ctx.moveTo(x0, y0);
    for (let i = 1; i < pts.length; i++) {
      const [x, y] = this.toPx(pts[i][0], pts[i][1]);
      ctx.lineTo(x, y);
    }
    ctx.closePath();
  }

  private bakeStaticMap() {
    const ctx = this.bgCanvas.getContext('2d')!;
    const w = this.bgCanvas.width;
    const h = this.bgCanvas.height;

    ctx.fillStyle = '#0e1621';
    ctx.fillRect(0, 0, w, h);

    // Campus boundary
    this.drawPoly(ctx, this.data.campusBoundary);
    ctx.fillStyle = '#182b24';
    ctx.fill();
    ctx.strokeStyle = 'rgba(134, 239, 172, 0.35)';
    ctx.lineWidth = 1.2;
    ctx.stroke();

    // Waters (白鹭湖 & ponds)
    for (const water of this.data.waters) {
      this.drawPoly(ctx, water.outer);
      ctx.fillStyle = '#1d6fa5';
      ctx.fill();
    }

    // Calibrated Inner Campus Canal
    for (const s of this.data.streams || []) {
      if (s.points.length < 2) continue;
      ctx.beginPath();
      const [sx0, sy0] = this.toPx(s.points[0][0], s.points[0][1]);
      ctx.moveTo(sx0, sy0);
      for (let i = 1; i < s.points.length; i++) {
        const [sx, sy] = this.toPx(s.points[i][0], s.points[i][1]);
        ctx.lineTo(sx, sy);
      }
      ctx.strokeStyle = '#1d6fa5';
      ctx.lineWidth = 2.8;
      ctx.stroke();
    }

    // Real 2026 Natural Ecological Islands inside 白鹭湖
    for (const isl of this.data.islands || []) {
      if (isl.outer && isl.outer.length >= 3) {
        this.drawPoly(ctx, isl.outer);
        ctx.fillStyle = '#264d36';
        ctx.fill();
      } else {
        const [ix, iy] = this.toPx(isl.center[0], isl.center[1]);
        ctx.save();
        ctx.translate(ix, iy);
        ctx.rotate(-isl.rot);
        ctx.beginPath();
        ctx.ellipse(0, 0, (isl.rx / this.range) * w * 0.5, (isl.rz / this.range) * h * 0.5, 0, 0, Math.PI * 2);
        ctx.fillStyle = '#264d36';
        ctx.fill();
        ctx.restore();
      }
    }

    // Roads
    for (const r of this.data.roads) {
      if (r.points.length < 2) continue;
      ctx.beginPath();
      const [x0, y0] = this.toPx(r.points[0][0], r.points[0][1]);
      ctx.moveTo(x0, y0);
      for (let i = 1; i < r.points.length; i++) {
        const [x, y] = this.toPx(r.points[i][0], r.points[i][1]);
        ctx.lineTo(x, y);
      }
      ctx.strokeStyle = r.name.includes('集美大道') ? 'rgba(245, 190, 90, 0.65)' : 'rgba(180, 198, 220, 0.32)';
      ctx.lineWidth = r.name.includes('集美大道') ? 2.4 : r.width >= 7 ? 1.3 : 0.7;
      ctx.stroke();
    }

    // Buildings (on-campus only)
    for (const b of this.data.buildings) {
      if (!b.inCampus) continue;
      this.drawPoly(ctx, b.outer);
      if (b.category === 'admin_tower' || b.category === 'library' || b.category === 'corridor_spine') {
        ctx.fillStyle = '#e5b85c';
      } else {
        ctx.fillStyle = '#c24a3a';
      }
      ctx.fill();
    }

    // Landmark pins
    for (const lm of this.data.landmarks) {
      const [lx, ly] = this.toPx(lm.target[0], lm.target[2]);
      ctx.beginPath();
      ctx.arc(lx, ly, 2.4, 0, Math.PI * 2);
      ctx.fillStyle = '#fff5d6';
      ctx.fill();
    }
  }

  public update(px: number, pz: number, headingRad: number) {
    const ctx = this.ctx;
    ctx.drawImage(this.bgCanvas, 0, 0);

    const [cx, cy] = this.toPx(px, pz);
    // Directional FOV cone
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(headingRad);
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, 22, -Math.PI / 2 - 0.45, -Math.PI / 2 + 0.45);
    ctx.closePath();
    ctx.fillStyle = 'rgba(230, 184, 92, 0.32)';
    ctx.fill();

    // Player pulsing arrow dot
    ctx.beginPath();
    ctx.arc(0, 0, 4.2, 0, Math.PI * 2);
    ctx.fillStyle = '#ffdf7e';
    ctx.fill();
    ctx.strokeStyle = '#111827';
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.restore();
  }
}
