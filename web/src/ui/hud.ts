import * as THREE from 'three';
import type { CampusData, LandmarkDef, TimeOfDay, ViewMode } from '../types';
import { getTerrainHeight } from '../world/terrainElevation';

export interface HudCallbacks {
  onSelectMode: (mode: ViewMode) => void;
  onSelectTime: (time: TimeOfDay) => void;
  onTeleportLandmark: (lm: LandmarkDef) => void;
  onToggleTrees?: () => boolean;
  onToggleClay?: () => void;
  onToggleFullscreen?: () => void;
  onBeforeInternalNavigate?: () => void;
}

export class CampusHud {
  private data: CampusData;
  private labelsLayer: HTMLElement;
  private hudRoot: HTMLElement;
  private restorePill: HTMLElement;
  private zonePill: HTMLElement;
  private coordsReadout: HTMLElement;
  private minimapPanel: HTMLElement;
  private landmarksPopover: HTMLElement;
  private hintWhisper: HTMLElement;

  private labelEls: { el: HTMLDivElement; pos: THREE.Vector3; maxDist: number; priority: number }[] = [];
  private occluders: { minX: number; maxX: number; minZ: number; maxZ: number; maxY: number; cx: number; cz: number }[] = [];
  private showLabels = true;
  private showMinimap = true;
  private uiHidden = false;
  private toastTimer: number | null = null;
  private tmpVec = new THREE.Vector3();
  private tmpDir = new THREE.Vector3();
  private pinnedZone: { name: string; originX: number; originZ: number } | null = null;

  constructor(data: CampusData, callbacks: HudCallbacks) {
    this.data = data;
    this.labelsLayer = document.getElementById('labels-layer')!;
    this.hudRoot = document.getElementById('hud-root')!;
    this.restorePill = document.getElementById('btn-restore-ui')!;
    this.zonePill = document.getElementById('zone-pill')!;
    this.coordsReadout = document.getElementById('coords-readout')!;
    this.minimapPanel = document.getElementById('minimap-panel')!;
    this.landmarksPopover = document.getElementById('landmarks-popover')!;
    this.hintWhisper = document.getElementById('hint-whisper')!;

    this.buildOccluders();
    this.buildFloatingLabels();
    this.buildLandmarkCards(callbacks);
    this.bindControls(callbacks);

    // On mobile screens, collapse minimap by default so the 3D campus viewport stays wide open!
    if (window.innerWidth <= 768) {
      this.showMinimap = false;
      this.minimapPanel.classList.add('hidden');
      document.getElementById('btn-minimap')?.classList.remove('active');
    }
  }

  private buildOccluders() {
    this.occluders = [];
    for (const b of this.data.buildings) {
      if (!b.inCampus || b.height < 8 || b.category === 'corridor_spine' || b.category === 'gate_wing') continue;
      let minX = Infinity;
      let maxX = -Infinity;
      let minZ = Infinity;
      let maxZ = -Infinity;
      for (const [x, z] of b.outer) {
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (z < minZ) minZ = z;
        if (z > maxZ) maxZ = z;
      }
      const baseY = getTerrainHeight(b.center[0], b.center[1]);
      this.occluders.push({ minX, maxX, minZ, maxZ, maxY: baseY + b.height + 1.5, cx: b.center[0], cz: b.center[1] });
    }
  }

  /** Fast 3D ray-vs-AABB occlusion test so distant labels NEVER bleed through taller foreground buildings! */
  private isOccludedByBuilding(camPos: THREE.Vector3, targetPos: THREE.Vector3): boolean {
    const ox = camPos.x;
    const oy = camPos.y;
    const oz = camPos.z;
    const dx = targetPos.x - ox;
    const dy = targetPos.y - oy;
    const dz = targetPos.z - oz;

    for (const box of this.occluders) {
      // Never let a building occlude its own rooftop label!
      if (Math.hypot(targetPos.x - box.cx, targetPos.z - box.cz) < 18) continue;
      let tmin = 0.02;
      let tmax = 0.94;

      if (Math.abs(dx) < 1e-6) {
        if (ox < box.minX || ox > box.maxX) continue;
      } else {
        const inv = 1 / dx;
        let t1 = (box.minX - ox) * inv;
        let t2 = (box.maxX - ox) * inv;
        if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
        tmin = Math.max(tmin, t1);
        tmax = Math.min(tmax, t2);
        if (tmin > tmax) continue;
      }

      if (Math.abs(dz) < 1e-6) {
        if (oz < box.minZ || oz > box.maxZ) continue;
      } else {
        const inv = 1 / dz;
        let t1 = (box.minZ - oz) * inv;
        let t2 = (box.maxZ - oz) * inv;
        if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
        tmin = Math.max(tmin, t1);
        tmax = Math.min(tmax, t2);
        if (tmin > tmax) continue;
      }

      if (Math.abs(dy) < 1e-6) {
        if (oy < 0 || oy > box.maxY) continue;
      } else {
        const inv = 1 / dy;
        let t1 = (0 - oy) * inv;
        let t2 = (box.maxY - oy) * inv;
        if (t1 > t2) { const tmp = t1; t1 = t2; t2 = tmp; }
        tmin = Math.max(tmin, t1);
        tmax = Math.min(tmax, t2);
        if (tmin > tmax) continue;
      }

      return true;
    }
    return false;
  }

  private buildFloatingLabels() {
    this.labelsLayer.innerHTML = '';
    const extraHeights: Record<string, number> = {
      campus_overview: 999,
      south_gate: 21,
      south_gate_calib: 999,
      west_gate: 11.5,
      east_gate: 10.5,
      admin_tower: 105,
      corridor_aerial: 25,
      sports_courts: 12,
      phoenix_east_pool: 14,
      roundabout_halls: 16,
      teaching_cg: 24,
      conference: 22,
      lin_plaza: 22,
      bailu_lake: 10,
      library: 28,
      academic_labs: 28,
      fanhua: 26,
      phoenix_zone: 24,
      phoenix_5: 24,
      stadium: 20,
      sports_music: 22,
      zijing_zone: 24,
    };
    for (const lm of this.data.landmarks) {
      // Skip virtual overview / calibration / corridor_walk / close-up micro-landmark pins so floating tags stay clean
      if (
        lm.id === 'corridor_walk' ||
        lm.id === 'campus_overview' ||
        lm.id === 'south_gate_calib' ||
        lm.id === 'west_gate_motto' ||
        lm.id === 'fanhua_east_stairs' ||
        lm.id === 'mechatronics_se_stairs' ||
        lm.id === 'commute_me_phoenix5' ||
        lm.id === 'mechatronics_stairs' ||
        lm.id === 'phoenix_east_stairs'
      ) continue;
      const div = document.createElement('div');
      div.className = 'landmark-tag';
      div.textContent = lm.short;
      this.labelsLayer.appendChild(div);
      this.labelEls.push({
        el: div,
        pos: new THREE.Vector3(lm.target[0], getTerrainHeight(lm.target[0], lm.target[2]) + (extraHeights[lm.id] ?? 24), lm.target[2]),
        maxDist: lm.id === 'admin_tower' ? 680 : 340,
        priority: 0,
      });
    }

    // V8 Smart Proximity Building Nameplates for named campus buildings (strictly occluded by foreground buildings!)
    const skipCats = new Set(['admin_tower', 'admin_podium', 'library', 'conference', 'gate_wing', 'stadium_stand']);
    const seenCoords = new Set<string>();
    for (const b of this.data.buildings) {
      if (!b.inCampus || !b.signCode || skipCats.has(b.category)) continue;
      const key = `${Math.round(b.center[0] / 8)}_${Math.round(b.center[1] / 8)}`;
      if (seenCoords.has(key)) continue;
      seenCoords.add(key);
      const div = document.createElement('div');
      div.className = 'building-tag';
      div.textContent = b.name || b.signCode;
      this.labelsLayer.appendChild(div);
      this.labelEls.push({
        el: div,
        pos: new THREE.Vector3(b.center[0], getTerrainHeight(b.center[0], b.center[1]) + Math.max(12, b.height + 2.8), b.center[1]),
        maxDist: 145,
        priority: 1,
      });
    }
  }

  private buildLandmarkCards(callbacks: HudCallbacks) {
    const grid = document.getElementById('landmarks-grid')!;
    grid.innerHTML = '';
    for (const lm of this.data.landmarks) {
      const btn = document.createElement('button');
      btn.className = 'landmark-card';
      const tagHtml = lm.zoneTag ? `<span class="landmark-zone-tag">${lm.zoneTag}</span>` : '';
      btn.innerHTML = `
        <div class="landmark-card-top">
          <div class="landmark-card-title">${lm.name}</div>
          ${tagHtml}
        </div>
        <div class="landmark-card-desc">${lm.desc}</div>
      `;
      btn.addEventListener('click', () => {
        const origin = lm.id === 'corridor_walk' ? lm.walkPos : lm.dronePos;
        this.pinnedZone = { name: lm.name, originX: origin[0], originZ: origin[2] };
        this.zonePill.textContent = lm.name;
        callbacks.onTeleportLandmark(lm);
        this.landmarksPopover.classList.add('hidden');
        document.getElementById('btn-landmarks')?.classList.remove('active');
      });
      grid.appendChild(btn);
    }
  }

  private bindControls(callbacks: HudCallbacks) {
    // View mode buttons
    document.querySelectorAll<HTMLButtonElement>('[data-mode]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const m = btn.dataset.mode as ViewMode;
        this.setActiveMode(m);
        callbacks.onSelectMode(m);
      });
    });

    // Time of day buttons
    document.querySelectorAll<HTMLButtonElement>('[data-time]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const t = btn.dataset.time as TimeOfDay;
        this.setActiveTime(t);
        callbacks.onSelectTime(t);
      });
    });

    // Landmark popover toggle
    const btnLm = document.getElementById('btn-landmarks')!;
    const toggleLandmarks = () => {
      const hidden = this.landmarksPopover.classList.toggle('hidden');
      btnLm.classList.toggle('active', !hidden);
    };
    btnLm.addEventListener('click', toggleLandmarks);
    document.getElementById('btn-close-landmarks')?.addEventListener('click', () => {
      this.landmarksPopover.classList.add('hidden');
      btnLm.classList.remove('active');
    });

    // Labels toggle
    const btnLabels = document.getElementById('btn-labels')!;
    const toggleLabels = () => {
      this.showLabels = !this.showLabels;
      btnLabels.classList.toggle('active', this.showLabels);
      this.labelsLayer.classList.toggle('hidden', !this.showLabels || this.uiHidden);
    };
    btnLabels.addEventListener('click', toggleLabels);

    // Minimap toggle
    const btnMap = document.getElementById('btn-minimap')!;
    const toggleMap = () => {
      this.showMinimap = !this.showMinimap;
      btnMap.classList.toggle('active', this.showMinimap);
      this.minimapPanel.classList.toggle('hidden', !this.showMinimap);
    };
    btnMap.addEventListener('click', toggleMap);

    // Pure cinema / Douyin recording mode (H)
    const toggleUiHidden = () => {
      this.uiHidden = !this.uiHidden;
      this.hudRoot.classList.toggle('hidden', this.uiHidden);
      this.labelsLayer.classList.toggle('hidden', this.uiHidden || !this.showLabels);
      this.restorePill.classList.toggle('hidden', !this.uiHidden);
    };
    document.getElementById('btn-hide-ui')?.addEventListener('click', toggleUiHidden);
    this.restorePill.addEventListener('click', toggleUiHidden);

    // V10.0 Campus vegetation quick toggle (V)
    document.getElementById('btn-trees')?.addEventListener('click', () => {
      if (callbacks.onToggleTrees) {
        const next = callbacks.onToggleTrees();
        this.setTreesState(next);
      }
    });

    // V4 Material / Clay quick toggle
    document.getElementById('btn-clay-toggle')?.addEventListener('click', () => {
      callbacks.onBeforeInternalNavigate?.();
      callbacks.onToggleClay?.();
    });

    // Fullscreen roam toggle (with Keyboard.lock Ctrl+W protection in Chromium)
    document.getElementById('btn-fullscreen')?.addEventListener('click', () => {
      callbacks.onToggleFullscreen?.();
    });

    // Keyboard shortcuts
    window.addEventListener('keydown', (e) => {
      if (e.repeat) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.code === 'Digit1') {
        this.setActiveMode('fpv');
        callbacks.onSelectMode('fpv');
      } else if (e.code === 'Digit2') {
        this.setActiveMode('tpv');
        callbacks.onSelectMode('tpv');
      } else if (e.code === 'Digit3') {
        this.setActiveMode('drone');
        callbacks.onSelectMode('drone');
      } else if (e.code === 'Digit4') {
        this.setActiveMode('cinema');
        callbacks.onSelectMode('cinema');
      } else if (e.code === 'KeyF') {
        callbacks.onToggleFullscreen?.();
      } else if (e.code === 'KeyH') {
        toggleUiHidden();
      } else if (e.code === 'KeyL') {
        toggleLabels();
      } else if (e.code === 'KeyM') {
        toggleMap();
      } else if (e.code === 'KeyT') {
        toggleLandmarks();
      } else if (e.code === 'KeyV') {
        if (callbacks.onToggleTrees) {
          const next = callbacks.onToggleTrees();
          this.setTreesState(next);
        }
      }
    });
  }

  public setTreesState(active: boolean) {
    const btn = document.getElementById('btn-trees');
    if (!btn) return;
    btn.classList.toggle('active', active);
    btn.title = active ? '隐藏校园植被进入纯基建巡检 (V)' : '恢复显示校园写实植被 (V)';
  }

  public setFullscreenState(active: boolean) {
    const btn = document.getElementById('btn-fullscreen');
    if (!btn) return;
    btn.textContent = active ? '退出全屏' : '全屏';
    btn.classList.toggle('active', active);
    btn.title = active
      ? '退出全屏漫游 (F / Esc)'
      : '全屏漫游 (F) · 全屏下自动锁定防误触 Ctrl+W 关闭网页';
  }

  public showToast(message: string, durationMs = 4600) {
    const el = document.getElementById('key-toast');
    if (!el) return;
    if (this.toastTimer !== null) {
      window.clearTimeout(this.toastTimer);
      this.toastTimer = null;
    }
    el.textContent = message;
    el.classList.remove('hidden', 'fade-out');
    this.toastTimer = window.setTimeout(() => {
      el.classList.add('fade-out');
      window.setTimeout(() => el.classList.add('hidden'), 360);
      this.toastTimer = null;
    }, durationMs);
  }

  public setActiveMode(mode: ViewMode) {
    document.querySelectorAll<HTMLButtonElement>('[data-mode]').forEach((b) => {
      b.classList.toggle('active', b.dataset.mode === mode);
    });
  }

  public setActiveTime(time: TimeOfDay) {
    document.querySelectorAll<HTMLButtonElement>('[data-time]').forEach((b) => {
      b.classList.toggle('active', b.dataset.time === time);
    });
  }

  public update(camera: THREE.PerspectiveCamera, px: number, pz: number, hasMoved: boolean) {
    if (hasMoved && !this.hintWhisper.classList.contains('faded')) {
      this.hintWhisper.classList.add('faded');
    }

    // Nearest landmark zone detection (uses look-ahead focal point & respects explicit teleport pin)
    if (this.pinnedZone) {
      if (Math.hypot(px - this.pinnedZone.originX, pz - this.pinnedZone.originZ) > 55) {
        this.pinnedZone = null;
      } else {
        this.zonePill.textContent = this.pinnedZone.name;
      }
    }
    if (!this.pinnedZone) {
      camera.getWorldDirection(this.tmpDir);
      const fx = px + this.tmpDir.x * 55;
      const fz = pz + this.tmpDir.z * 55;
      let best = this.data.landmarks[0];
      let bestD = Infinity;
      for (const lm of this.data.landmarks) {
        const d = Math.hypot(fx - lm.target[0], fz - lm.target[2]);
        if (d < bestD) {
          bestD = d;
          best = lm;
        }
      }
      if (best) {
        this.zonePill.textContent = best.name;
      }
    }
    this.coordsReadout.textContent = `${Math.round(px)}m, ${Math.round(-pz)}m`;

    // Project 3D landmark floating badges with screen-space collision avoidance & minimap safe-zone clipping
    if (!this.showLabels || this.uiHidden) return;
    const canvasEl = document.getElementById('scene-canvas');
    const w = canvasEl?.clientWidth || window.innerWidth;
    const h = canvasEl?.clientHeight || window.innerHeight;
    const placed: { x: number; y: number; hw: number; hh: number }[] = [];

    // Sort by priority (major landmarks first), then camera distance so nearer tags win screen space cleanly
    const sorted = this.labelEls
      .map((item) => ({ item, dist: camera.position.distanceTo(item.pos) }))
      .sort((a, b) => (a.item.priority !== b.item.priority ? a.item.priority - b.item.priority : a.dist - b.dist));

    for (const { item, dist } of sorted) {
      if (dist > item.maxDist || this.isOccludedByBuilding(camera.position, item.pos)) {
        item.el.style.display = 'none';
        continue;
      }
      this.tmpVec.copy(item.pos).project(camera);
      if (this.tmpVec.z > 1) {
        item.el.style.display = 'none';
        continue;
      }
      const sx = (this.tmpVec.x * 0.5 + 0.5) * w;
      const sy = (-this.tmpVec.y * 0.5 + 0.5) * h;

      // Safe viewport margins & avoid top-right minimap box + bottom dock + top-left brand badge
      const inMinimap = this.showMinimap && sx > w - 248 && sy < 292;
      const inTopLeft = sx < 245 && sy < 95;
      const inBottomDock = sy > h - 86;
      if (sx < 58 || sx > w - 58 || sy < 44 || inBottomDock || inMinimap || inTopLeft) {
        item.el.style.display = 'none';
        continue;
      }

      // Prevent overlapping labels from stacking on top of each other
      const hw = item.priority === 0 ? 56 : 48;
      const hh = item.priority === 0 ? 15 : 13;
      let overlaps = false;
      for (const p of placed) {
        if (Math.abs(sx - p.x) < hw + p.hw && Math.abs(sy - p.y) < hh + p.hh) {
          overlaps = true;
          break;
        }
      }
      if (overlaps) {
        item.el.style.display = 'none';
        continue;
      }

      placed.push({ x: sx, y: sy, hw, hh });
      item.el.style.display = 'flex';
      item.el.style.left = `${sx}px`;
      item.el.style.top = `${sy}px`;
      const alpha = THREE.MathUtils.clamp(1.12 - dist / (item.maxDist * 0.96), 0.42, 1);
      item.el.style.opacity = alpha.toFixed(2);
    }
  }
}
