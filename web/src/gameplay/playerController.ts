import * as THREE from 'three';
import type { ColliderBox, LandmarkDef, ViewMode } from '../types';
import { getTerrainHeight, walkingHeight } from '../world/terrainElevation';

function pointInPoly(x: number, z: number, poly: [number, number][]): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0];
    const zi = poly[i][1];
    const xj = poly[j][0];
    const zj = poly[j][1];
    const intersect = zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi + 1e-10) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

export class PlayerController {
  public mode: ViewMode = 'tpv';
  public position = new THREE.Vector3(276, 0, 566);
  public yaw = 0.54; // Facing northwest straight through South Gate toward Admin Tower!
  public pitch = -0.06;
  public hasMoved = false;

  private camera: THREE.PerspectiveCamera;
  private domElement: HTMLElement;
  private colliders: ColliderBox[];
  private avatarGroup: THREE.Group;
  private leftLeg!: THREE.Mesh;
  private rightLeg!: THREE.Mesh;
  private leftArm!: THREE.Mesh;
  private rightArm!: THREE.Mesh;

  private keys = new Set<string>();
  private isDragging = false;
  private lastPointerX = 0;
  private lastPointerY = 0;
  private tpvDistance = 9.5;
  private walkPhase = 0;
  private onElevatedCorridor = false;
  private droneVelocity = new THREE.Vector3();
  private dronePos = new THREE.Vector3(318, 42, 620);

  // Smooth drone camera fly-to transition for landmark clicks
  private flyAnim: {
    startPos: THREE.Vector3;
    endPos: THREE.Vector3;
    startYaw: number;
    endYaw: number;
    startPitch: number;
    endPitch: number;
    elapsed: number;
    duration: number;
  } | null = null;

  // Touch input state
  private touchMoveX = 0;
  private touchMoveZ = 0;
  private touchAlt = 0;

  // Cinematic spline flythrough for Douyin video recording
  private cinemaPosCurve: THREE.CatmullRomCurve3;
  private cinemaLookCurve: THREE.CatmullRomCurve3;
  private cinemaT = 0;

  constructor(
    scene: THREE.Scene,
    camera: THREE.PerspectiveCamera,
    domElement: HTMLElement,
    colliders: ColliderBox[],
  ) {
    this.camera = camera;
    this.domElement = domElement;
    this.colliders = colliders;

    // Build realistic collegiate explorer avatar for Third-Person mode
    this.avatarGroup = this.createExplorerAvatar();
    scene.add(this.avatarGroup);

    // V4 Authentic HQU Douyin Official Aerial Tour Spline
    this.cinemaPosCurve = new THREE.CatmullRomCurve3(
      [
        new THREE.Vector3(295, 24, 628),  // Approach over Jimei Ave BRT & Pedestrian Overpass
        new THREE.Vector3(248, 16, 542),  // Glide straight through Twin-Arch South Gate & Keyhole Pool
        new THREE.Vector3(235, 42, 425),  // Rise above stepped axial lawn & red welcome banner
        new THREE.Vector3(315, 76, 395),  // Orbit 博士帽 Main Tower + 210° White Crescent Podium
        new THREE.Vector3(62, 34, 340),   // Sweep low over 白鹭湖 SE wooded peninsula
        new THREE.Vector3(-126, 22, 232), // Fly past Dragon Boat dock & moored dragon boats
        new THREE.Vector3(-232, 48, 42),  // Iconic Douyin shot: dive along 683m red-tower corridor!
        new THREE.Vector3(-348, 38, 46),  // Orbit NW 王源兴 Conference Center fan
        new THREE.Vector3(64, 44, 68),    // Pan over Inner Canal toward 郑年锦图书馆 cobalt cube & narrow canal
        new THREE.Vector3(242, 56, -85),  // Showcase Library red cantilevered roof beam & roof garden
        new THREE.Vector3(492, 62, -330), // Sweep over NE Stadium red-blue striped grandstand
        new THREE.Vector3(398, 52, 210),  // Golden-hour return arc over 凤凰苑 & East crescent
      ],
      true,
      'centripetal',
    );

    this.cinemaLookCurve = new THREE.CatmullRomCurve3(
      [
        new THREE.Vector3(248, 10, 511),  // South Gate twin arches
        new THREE.Vector3(212, 28, 355),  // Look through Gate to 博士帽 Tower
        new THREE.Vector3(201, 46, 289),  // 博士帽 mortarboard cap
        new THREE.Vector3(205, 22, 295),  // Crescent ring podium & inner lawn
        new THREE.Vector3(-55, 10, 215),  // 白鹭湖 & Dragon Boat dock
        new THREE.Vector3(-82, 14, 128),  // 683m Corridor & red towers
        new THREE.Vector3(90, 22, 215),   // Look straight down 683m red-tower axis to 博士帽!
        new THREE.Vector3(-307, 12, -24), // Wang Yuanxing Conference Center
        new THREE.Vector3(171, 14, -28),  // Zheng Nianjin Library cobalt glass cube
        new THREE.Vector3(186, 14, -36),  // Library roof garden & red crossbar
        new THREE.Vector3(415, 8, -427),  // NE Stadium track & red-blue grandstand
        new THREE.Vector3(222, 28, 380),  // South Gate + 博士帽 sunset skyline
      ],
      true,
      'centripetal',
    );

    this.bindInputs();
    this.bindTouchControls();
    this.syncCameraInstant();
  }

  private createExplorerAvatar(): THREE.Group {
    const g = new THREE.Group();
    const skinMat = new THREE.MeshStandardMaterial({ color: '#e6c2a2', roughness: 0.72 });
    const hairMat = new THREE.MeshStandardMaterial({ color: '#1f1c1b', roughness: 0.85 });
    const jacketMat = new THREE.MeshStandardMaterial({ color: '#1e3554', roughness: 0.78 }); // Crisp collegiate navy jacket
    const shirtMat = new THREE.MeshStandardMaterial({ color: '#f2f4f7', roughness: 0.8 });
    const pantsMat = new THREE.MeshStandardMaterial({ color: '#2b3038', roughness: 0.85 });
    const packMat = new THREE.MeshStandardMaterial({ color: '#8f2c24', roughness: 0.8 }); // HQU crimson backpack

    // Torso
    const torso = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.62, 0.25), jacketMat);
    torso.position.y = 1.16;
    torso.castShadow = true;
    g.add(torso);

    const collar = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.56, 0.26), shirtMat);
    collar.position.set(0, 1.16, 0.005);
    g.add(collar);

    const backpack = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.44, 0.16), packMat);
    backpack.position.set(0, 1.18, -0.18);
    backpack.castShadow = true;
    g.add(backpack);

    // Head + Hair
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.145, 14, 14), skinMat);
    head.position.y = 1.63;
    head.castShadow = true;
    g.add(head);

    const hair = new THREE.Mesh(new THREE.SphereGeometry(0.155, 12, 10, 0, Math.PI * 2, 0, Math.PI * 0.58), hairMat);
    hair.position.set(0, 1.65, -0.01);
    g.add(hair);

    // Articulated Limbs pivoted at hips & shoulders
    const legGeo = new THREE.BoxGeometry(0.15, 0.78, 0.16);
    legGeo.translate(0, -0.39, 0);
    this.leftLeg = new THREE.Mesh(legGeo, pantsMat);
    this.leftLeg.position.set(-0.12, 0.82, 0);
    this.leftLeg.castShadow = true;
    this.rightLeg = new THREE.Mesh(legGeo, pantsMat);
    this.rightLeg.position.set(0.12, 0.82, 0);
    this.rightLeg.castShadow = true;
    g.add(this.leftLeg, this.rightLeg);

    const armGeo = new THREE.BoxGeometry(0.12, 0.56, 0.13);
    armGeo.translate(0, -0.28, 0);
    this.leftArm = new THREE.Mesh(armGeo, jacketMat);
    this.leftArm.position.set(-0.3, 1.42, 0);
    this.leftArm.castShadow = true;
    this.rightArm = new THREE.Mesh(armGeo, jacketMat);
    this.rightArm.position.set(0.3, 1.42, 0);
    this.rightArm.castShadow = true;
    g.add(this.leftArm, this.rightArm);

    g.position.copy(this.position);
    return g;
  }

  private bindInputs() {
    window.addEventListener('keydown', (e) => {
      const code = e.code;
      this.keys.add(code);
      if (['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(code)) {
        this.hasMoved = true;
      }
    });
    window.addEventListener('keyup', (e) => {
      this.keys.delete(e.code);
    });
    window.addEventListener('blur', () => {
      this.keys.clear();
      this.isDragging = false;
    });

    this.domElement.addEventListener('pointerdown', (e) => {
      if (e.button !== 0 && e.button !== 2) return;
      this.isDragging = true;
      this.lastPointerX = e.clientX;
      this.lastPointerY = e.clientY;
    });
    window.addEventListener('pointermove', (e) => {
      if (!this.isDragging || this.mode === 'cinema') return;
      const dx = e.clientX - this.lastPointerX;
      const dy = e.clientY - this.lastPointerY;
      this.lastPointerX = e.clientX;
      this.lastPointerY = e.clientY;
      const sens = 0.0042;
      this.yaw -= dx * sens;
      this.pitch = THREE.MathUtils.clamp(this.pitch - dy * sens, -1.35, 1.15);
    });
    window.addEventListener('pointerup', () => {
      this.isDragging = false;
    });
    this.domElement.addEventListener('contextmenu', (e) => e.preventDefault());

    this.domElement.addEventListener(
      'wheel',
      (e) => {
        if (this.mode === 'tpv') {
          this.tpvDistance = THREE.MathUtils.clamp(this.tpvDistance + e.deltaY * 0.008, 4.2, 22);
        } else if (this.mode === 'drone') {
          const minDroneY = getTerrainHeight(this.dronePos.x, this.dronePos.z) + 2.5;
          this.dronePos.y = THREE.MathUtils.clamp(this.dronePos.y + e.deltaY * 0.04, minDroneY, 260);
        }
      },
      { passive: true },
    );
  }

  private bindTouchControls() {
    // Only show virtual touch joystick on true touch-primary mobile/tablet screens (not Windows mouse PCs!)
    const isCoarsePointer = window.matchMedia && window.matchMedia('(pointer: coarse)').matches;
    const container = document.getElementById('touch-controls');
    if (!isCoarsePointer || !container) return;
    container.classList.remove('hidden');

    const joy = document.getElementById('touch-joystick');
    const knob = document.getElementById('touch-knob');
    if (joy && knob) {
      let activeId: number | null = null;
      const maxR = 36;
      const updateJoy = (clientX: number, clientY: number) => {
        const rect = joy.getBoundingClientRect();
        const cx = rect.left + rect.width / 2;
        const cy = rect.top + rect.height / 2;
        let dx = clientX - cx;
        let dy = clientY - cy;
        const d = Math.hypot(dx, dy);
        if (d > maxR) {
          dx = (dx / d) * maxR;
          dy = (dy / d) * maxR;
        }
        knob.style.transform = `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px))`;
        this.touchMoveX = dx / maxR;
        this.touchMoveZ = dy / maxR;
        this.hasMoved = true;
      };
      joy.addEventListener('pointerdown', (e) => {
        activeId = e.pointerId;
        joy.setPointerCapture(e.pointerId);
        updateJoy(e.clientX, e.clientY);
      });
      joy.addEventListener('pointermove', (e) => {
        if (e.pointerId !== activeId) return;
        updateJoy(e.clientX, e.clientY);
      });
      const resetJoy = () => {
        activeId = null;
        knob.style.transform = 'translate(-50%, -50%)';
        this.touchMoveX = 0;
        this.touchMoveZ = 0;
      };
      joy.addEventListener('pointerup', resetJoy);
      joy.addEventListener('pointercancel', resetJoy);
    }

    const up = document.getElementById('touch-up');
    const dn = document.getElementById('touch-down');
    up?.addEventListener('pointerdown', () => (this.touchAlt = 1));
    up?.addEventListener('pointerup', () => (this.touchAlt = 0));
    dn?.addEventListener('pointerdown', () => (this.touchAlt = -1));
    dn?.addEventListener('pointerup', () => (this.touchAlt = 0));
  }

  public setMode(mode: ViewMode) {
    if (mode === this.mode) return;
    if (mode === 'drone') {
      // Launch drone seamlessly from current camera position
      this.onElevatedCorridor = false;
      this.dronePos.copy(this.camera.position);
      this.dronePos.y = Math.max(this.dronePos.y, getTerrainHeight(this.dronePos.x, this.dronePos.z) + 18);
      this.droneVelocity.set(0, 0, 0);
    } else if (this.mode === 'drone' && (mode === 'fpv' || mode === 'tpv')) {
      // Drop explorer gracefully onto terrain below current drone spot
      this.onElevatedCorridor = false;
      const gx = this.dronePos.x;
      const gz = this.dronePos.z;
      this.position.set(gx, walkingHeight(gx, gz), gz);
      this.pitch = THREE.MathUtils.clamp(this.pitch, -0.5, 0.5);
    }
    this.mode = mode;
    this.avatarGroup.visible = mode === 'tpv';
  }

  public flyToLandmark(lm: LandmarkDef, duration = 0.72) {
    if (lm.id === 'corridor_walk' || this.mode === 'fpv' || this.mode === 'tpv') {
      this.flyAnim = null;
      this.teleportToLandmark(lm);
      return;
    }
    if (this.mode === 'cinema') {
      this.setMode('drone');
    }
    const endH = getTerrainHeight(lm.dronePos[0], lm.dronePos[2]);
    const targetH = getTerrainHeight(lm.target[0], lm.target[2]);
    const endPos = new THREE.Vector3(lm.dronePos[0], lm.dronePos[1] + endH, lm.dronePos[2]);
    const look = new THREE.Vector3(lm.target[0], lm.target[1] + targetH, lm.target[2]);
    const d = look.clone().sub(endPos);
    const endYaw = Math.atan2(-d.x, -d.z);
    const endPitch = Math.atan2(d.y, Math.hypot(d.x, d.z));

    // Shortest-angle delta for yaw
    let dyaw = endYaw - this.yaw;
    while (dyaw > Math.PI) dyaw -= Math.PI * 2;
    while (dyaw < -Math.PI) dyaw += Math.PI * 2;

    this.onElevatedCorridor = false;
    this.droneVelocity.set(0, 0, 0);
    this.position.set(lm.walkPos[0], walkingHeight(lm.walkPos[0], lm.walkPos[2]), lm.walkPos[2]);
    this.flyAnim = {
      startPos: this.dronePos.clone(),
      endPos,
      startYaw: this.yaw,
      endYaw: this.yaw + dyaw,
      startPitch: this.pitch,
      endPitch,
      elapsed: 0,
      duration: Math.max(0.2, duration),
    };
  }

  public teleportToLandmark(lm: LandmarkDef) {
    this.flyAnim = null;
    // Special immersive V4 landmark: drop straight INSIDE the walkable 2F 683m red-brick corridor!
    if (lm.id === 'corridor_walk') {
      if (this.mode !== 'fpv' && this.mode !== 'tpv') {
        this.setMode('fpv');
      }
      this.onElevatedCorridor = true;
      const baseH = getTerrainHeight(lm.walkPos[0], lm.walkPos[2]);
      this.position.set(lm.walkPos[0], baseH + 5.38, lm.walkPos[2]);
      const look = new THREE.Vector3(lm.target[0], lm.target[1] + getTerrainHeight(lm.target[0], lm.target[2]), lm.target[2]);
      const d = look.clone().sub(new THREE.Vector3(this.position.x, this.position.y + 1.75, this.position.z));
      this.yaw = Math.atan2(-d.x, -d.z);
      this.pitch = 0.01;
      this.avatarGroup.position.copy(this.position);
      this.avatarGroup.rotation.y = this.yaw + Math.PI;
      this.syncCameraInstant();
      return;
    }

    this.onElevatedCorridor = false;
    if (this.mode === 'cinema') {
      this.setMode('drone');
    }
    const targetH = getTerrainHeight(lm.target[0], lm.target[2]);
    if (this.mode === 'drone') {
      const droneH = getTerrainHeight(lm.dronePos[0], lm.dronePos[2]);
      this.dronePos.set(lm.dronePos[0], lm.dronePos[1] + droneH, lm.dronePos[2]);
      this.droneVelocity.set(0, 0, 0);
      const look = new THREE.Vector3(lm.target[0], lm.target[1] + targetH, lm.target[2]);
      const d = look.clone().sub(this.dronePos);
      this.yaw = Math.atan2(-d.x, -d.z);
      this.pitch = Math.atan2(d.y, Math.hypot(d.x, d.z));
      this.position.set(lm.walkPos[0], walkingHeight(lm.walkPos[0], lm.walkPos[2]), lm.walkPos[2]);
    } else {
      const groundY = walkingHeight(lm.walkPos[0], lm.walkPos[2]);
      this.position.set(lm.walkPos[0], groundY, lm.walkPos[2]);
      const look = new THREE.Vector3(lm.target[0], lm.target[1] + targetH, lm.target[2]);
      const eye = new THREE.Vector3(this.position.x, this.position.y + 1.75, this.position.z);
      const d = look.clone().sub(eye);
      this.yaw = Math.atan2(-d.x, -d.z);
      this.pitch = THREE.MathUtils.clamp(Math.atan2(d.y, Math.hypot(d.x, d.z)), -0.35, 0.35);
      this.avatarGroup.position.copy(this.position);
      this.avatarGroup.rotation.y = this.yaw + Math.PI;
    }
    this.syncCameraInstant();
  }

  public teleportToXZ(x: number, z: number) {
    this.onElevatedCorridor = false;
    if (this.mode === 'cinema') this.setMode('drone');
    if (this.mode === 'drone') {
      this.dronePos.set(x, Math.max(getTerrainHeight(x, z) + 45, this.dronePos.y), z);
    } else {
      this.position.set(x, walkingHeight(x, z), z);
    }
    this.syncCameraInstant();
  }

  private hitsBuilding(x: number, z: number): boolean {
    const pad = 1.1;
    for (const c of this.colliders) {
      if (x < c.minX - pad || x > c.maxX + pad || z < c.minZ - pad || z > c.maxZ + pad) continue;
      if (!c.poly || pointInPoly(x, z, c.poly)) return true;
    }
    return false;
  }

  public getCurrentXZ(): [number, number] {
    if (this.mode === 'drone') return [this.dronePos.x, this.dronePos.z];
    if (this.mode === 'cinema') return [this.camera.position.x, this.camera.position.z];
    return [this.position.x, this.position.z];
  }

  public getHeadingRadians(): number {
    const dir = new THREE.Vector3();
    this.camera.getWorldDirection(dir);
    return Math.atan2(dir.x, -dir.z);
  }

  private syncCameraInstant() {
    this.avatarGroup.visible = this.mode === 'tpv';
    const fwd = new THREE.Vector3(
      -Math.sin(this.yaw) * Math.cos(this.pitch),
      Math.sin(this.pitch),
      -Math.cos(this.yaw) * Math.cos(this.pitch),
    );
    if (this.mode === 'fpv') {
      this.camera.position.set(this.position.x, this.position.y + 1.75, this.position.z);
      this.camera.lookAt(this.camera.position.clone().add(fwd));
    } else if (this.mode === 'tpv') {
      this.avatarGroup.position.copy(this.position);
      const headPos = new THREE.Vector3(this.position.x, this.position.y + 2.0, this.position.z);
      const camPos = headPos.clone().addScaledVector(fwd, -this.tpvDistance);
      const camGround = getTerrainHeight(camPos.x, camPos.z);
      camPos.y = Math.max(camGround + 1.25, this.position.y + 1.2, camPos.y + 1.6);
      this.camera.position.copy(camPos);
      this.camera.lookAt(headPos.x, headPos.y + 0.3, headPos.z);
    } else if (this.mode === 'drone') {
      this.camera.position.copy(this.dronePos);
      this.camera.lookAt(this.dronePos.clone().add(fwd));
    }
  }

  public update(dt: number) {
    const safeDt = Math.min(dt, 0.06);

    if (this.mode === 'cinema') {
      this.avatarGroup.visible = false;
      this.cinemaT = (this.cinemaT + safeDt * 0.016) % 1;
      const p = this.cinemaPosCurve.getPointAt(this.cinemaT);
      const look = this.cinemaLookCurve.getPointAt(this.cinemaT);
      this.camera.position.lerp(p, Math.min(1, safeDt * 3.5));
      this.camera.lookAt(look);
      return;
    }

    // Gather movement axes (WASD + Arrows + Mobile Joystick)
    let moveForward = -this.touchMoveZ;
    let moveRight = this.touchMoveX;
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) moveForward += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) moveForward -= 1;
    if (this.keys.has('KeyD') || this.keys.has('ArrowRight')) moveRight += 1;
    if (this.keys.has('KeyA') || this.keys.has('ArrowLeft')) moveRight -= 1;

    let moveUp = this.touchAlt;
    if (this.keys.has('KeyE') || this.keys.has('Space')) moveUp += 1;
    if (this.keys.has('KeyQ') || this.keys.has('KeyC')) moveUp -= 1;

    const sprint = this.keys.has('ShiftLeft') || this.keys.has('ShiftRight');

    // Horizontal basis vectors from yaw
    const fwdX = -Math.sin(this.yaw);
    const fwdZ = -Math.cos(this.yaw);
    const rightX = Math.cos(this.yaw);
    const rightZ = -Math.sin(this.yaw);

    if (this.mode === 'drone') {
      this.avatarGroup.visible = false;
      if (this.flyAnim) {
        if (Math.abs(moveForward) > 0.01 || Math.abs(moveRight) > 0.01 || Math.abs(moveUp) > 0.01 || this.isDragging) {
          this.flyAnim = null;
        } else {
          this.flyAnim.elapsed += safeDt;
          const rawT = Math.min(1, this.flyAnim.elapsed / this.flyAnim.duration);
          const ease = rawT < 0.5 ? 4 * rawT * rawT * rawT : 1 - Math.pow(-2 * rawT + 2, 3) / 2;
          this.dronePos.lerpVectors(this.flyAnim.startPos, this.flyAnim.endPos, ease);
          this.yaw = THREE.MathUtils.lerp(this.flyAnim.startYaw, this.flyAnim.endYaw, ease);
          this.pitch = THREE.MathUtils.lerp(this.flyAnim.startPitch, this.flyAnim.endPitch, ease);
          if (rawT >= 1) this.flyAnim = null;
          this.syncCameraInstant();
          return;
        }
      }
      const speed = sprint ? 85 : 34;
      const targetVx = (fwdX * moveForward + rightX * moveRight) * speed;
      const targetVz = (fwdZ * moveForward + rightZ * moveRight) * speed;
      const targetVy = moveUp * (sprint ? 42 : 20);

      const damp = Math.min(1, safeDt * 6.5);
      this.droneVelocity.x += (targetVx - this.droneVelocity.x) * damp;
      this.droneVelocity.y += (targetVy - this.droneVelocity.y) * damp;
      this.droneVelocity.z += (targetVz - this.droneVelocity.z) * damp;

      this.dronePos.addScaledVector(this.droneVelocity, safeDt);
      this.dronePos.x = THREE.MathUtils.clamp(this.dronePos.x, -760, 760);
      this.dronePos.z = THREE.MathUtils.clamp(this.dronePos.z, -700, 760);
      const droneMinY = getTerrainHeight(this.dronePos.x, this.dronePos.z) + 2.5;
      this.dronePos.y = THREE.MathUtils.clamp(this.dronePos.y, droneMinY, 280);

      const lookDir = new THREE.Vector3(
        -Math.sin(this.yaw) * Math.cos(this.pitch),
        Math.sin(this.pitch),
        -Math.cos(this.yaw) * Math.cos(this.pitch),
      );
      this.camera.position.copy(this.dronePos);
      this.camera.lookAt(this.dronePos.clone().add(lookDir));
      return;
    }

    // Grounded Walk / Third-Person Roam
    const len = Math.hypot(moveForward, moveRight);
    const speed = sprint ? 18.0 : 8.2;
    let isMoving = false;
    if (len > 0.05) {
      isMoving = true;
      const nf = moveForward / Math.max(1, len);
      const nr = moveRight / Math.max(1, len);
      const dx = (fwdX * nf + rightX * nr) * speed * safeDt;
      const dz = (fwdZ * nf + rightZ * nr) * speed * safeDt;

      // Elevated 2F 683m red-brick corridor railing bounds: keep player walking cleanly down the 7.8m deck!
      if (this.onElevatedCorridor) {
        const ax = -278.0;
        const az = -4.0;
        const bx = 132.0;
        const bz = 246.0;
        const vx = bx - ax;
        const vz = bz - az;
        const vLen = Math.hypot(vx, vz);
        const ux = vx / vLen;
        const uz = vz / vLen;
        const px = -uz;
        const pz = ux;

        const nx = this.position.x + dx;
        const nz = this.position.z + dz;
        const relX = nx - ax;
        const relZ = nz - az;
        const along = relX * ux + relZ * uz;
        const side = THREE.MathUtils.clamp(relX * px + relZ * pz, -3.15, 3.15);
        if (along < -2.0 || along > vLen + 2.0) {
          this.onElevatedCorridor = false;
          this.position.set(nx, walkingHeight(nx, nz), nz);
        } else {
          this.position.x = ax + ux * along + px * side;
          this.position.z = az + uz * along + pz * side;
          this.position.y = getTerrainHeight(this.position.x, this.position.z) + 5.38;
        }
      } else {
        // Smooth axis-separated ground collision sliding + real 3D uphill/downhill slope following!
        const tryX = THREE.MathUtils.clamp(this.position.x + dx, -680, 680);
        if (!this.hitsBuilding(tryX, this.position.z)) {
          this.position.x = tryX;
        }
        const tryZ = THREE.MathUtils.clamp(this.position.z + dz, -660, 680);
        if (!this.hitsBuilding(this.position.x, tryZ)) {
          this.position.z = tryZ;
        }
        this.position.y = walkingHeight(this.position.x, this.position.z);
      }

      // Smoothly turn explorer toward movement direction
      const targetRot = Math.atan2(dx, dz);
      let diff = targetRot - this.avatarGroup.rotation.y;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      this.avatarGroup.rotation.y += diff * Math.min(1, safeDt * 10);
      this.walkPhase += safeDt * (sprint ? 13 : 8.5);
    } else {
      this.walkPhase = 0;
    }

    // Animate explorer limbs naturally
    const swing = isMoving ? Math.sin(this.walkPhase) * 0.58 : 0;
    this.leftLeg.rotation.x += (swing - this.leftLeg.rotation.x) * Math.min(1, safeDt * 12);
    this.rightLeg.rotation.x += (-swing - this.rightLeg.rotation.x) * Math.min(1, safeDt * 12);
    this.leftArm.rotation.x += (-swing * 0.7 - this.leftArm.rotation.x) * Math.min(1, safeDt * 12);
    this.rightArm.rotation.x += (swing * 0.7 - this.rightArm.rotation.x) * Math.min(1, safeDt * 12);

    if (!this.onElevatedCorridor) {
      this.position.y = walkingHeight(this.position.x, this.position.z);
    }
    this.avatarGroup.position.copy(this.position);
    this.avatarGroup.visible = this.mode === 'tpv';

    const lookDir = new THREE.Vector3(
      -Math.sin(this.yaw) * Math.cos(this.pitch),
      Math.sin(this.pitch),
      -Math.cos(this.yaw) * Math.cos(this.pitch),
    );

    if (this.mode === 'fpv') {
      const bob = isMoving ? Math.abs(Math.sin(this.walkPhase)) * 0.065 : 0;
      const eye = new THREE.Vector3(this.position.x, this.position.y + 1.75 + bob, this.position.z);
      this.camera.position.lerp(eye, Math.min(1, safeDt * 18));
      this.camera.lookAt(this.camera.position.clone().add(lookDir));
    } else {
      // Smooth spring-damped third-person over-shoulder camera (never clips into uphill slopes!)
      const targetPos = new THREE.Vector3(this.position.x, this.position.y + 2.0, this.position.z);
      const desiredCam = targetPos.clone().addScaledVector(lookDir, -this.tpvDistance);
      const camGround = getTerrainHeight(desiredCam.x, desiredCam.z);
      desiredCam.y = Math.max(camGround + 1.25, this.position.y + 1.25, desiredCam.y + 1.5);
      this.camera.position.lerp(desiredCam, Math.min(1, safeDt * 10));
      this.camera.lookAt(targetPos.x, targetPos.y + 0.35, targetPos.z);
    }
  }
}
