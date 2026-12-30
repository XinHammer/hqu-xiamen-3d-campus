import * as THREE from 'three';
import type { WaterUniforms } from './waterShader';

// Layer 3 contains the sky, architecture, stonework, islands and deck. Neither
// the water nor the gate's own reflectors participate in this pass.
export const lakeLayer = 3;
export const waterLevel = -0.68;

export function createLakeReflection(scene: THREE.Scene, uniforms: WaterUniforms, sky: THREE.Mesh) {
  const mirror = new THREE.PerspectiveCamera();
  mirror.layers.set(lakeLayer);
  const target = new THREE.WebGLRenderTarget(512, 320, {
    type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter,
  });
  const frustum = new THREE.Frustum();
  const vp = new THREE.Matrix4(), previous = new THREE.Matrix4();
  const direction = new THREE.Vector3(), savedSky = new THREE.Vector3();
  const bounds = scene.children.filter(o => o.userData.lakeSurface).map(o => new THREE.Box3().setFromObject(o));
  let last = -10, delay = 0, quality = 1, count = 0;
  const previousSun = new THREE.Vector3();
  uniforms.uLake.value = target.texture;

  return (renderer: THREE.WebGLRenderer, camera: THREE.PerspectiveCamera, time: number, fps: number) => {
    camera.updateMatrixWorld();
    vp.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
    frustum.setFromProjectionMatrix(vp);
    if (camera.position.y <= waterLevel || camera.position.y > 245 || !bounds.some(b=>frustum.intersectsBox(b))) {
      uniforms.uLakeWeight.value = 0;
      return;
    }
    const moved = !previous.equals(vp);
    const dirty = !uniforms.uLakeWeight.value || count !== scene.children.length;
    const lighting = previousSun.distanceToSquared(uniforms.uSunDir.value) > .0004;
    if (!dirty && !moved && !lighting && time-last < .85) return;
    const jump = mirror.position.distanceToSquared(direction.set(camera.position.x,2*waterLevel-camera.position.y,camera.position.z)) > 36;
    if (!dirty && !jump && (moved || lighting) && delay-- > 0) return;
    if (fps < 33) quality = .62;
    else if (fps > 48) quality = 1;
    const w = Math.round(quality * Math.min(640,renderer.domElement.width*.38));
    target.setSize(Math.max(1,w),Math.max(1,Math.round(w/camera.aspect)));
    previous.copy(vp);
    previousSun.copy(uniforms.uSunDir.value);
    last=time;
    count=scene.children.length;
    delay=quality < 1 ? 3 : 1;

    mirror.position.copy(direction);
    camera.getWorldDirection(direction);
    direction.y *= -1;
    mirror.up.set(0,1,0).applyQuaternion(camera.quaternion);
    mirror.up.y *= -1;
    mirror.lookAt(direction.add(mirror.position));
    mirror.updateMatrixWorld();
    mirror.projectionMatrix.copy(camera.projectionMatrix);
    mirror.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
    uniforms.uLakeVP.value.multiplyMatrices(mirror.projectionMatrix,mirror.matrixWorldInverse);
    uniforms.uLakeWeight.value = 1;

    // Reuse the main shadow atlas. Preserve the exact capture transform between
    // updates so a moving camera still projects stationary reflections.
    const oldTarget=renderer.getRenderTarget(), auto=renderer.shadowMap.autoUpdate, needs=renderer.shadowMap.needsUpdate;
    savedSky.copy(sky.position);
    try {
      sky.position.copy(mirror.position);
      renderer.shadowMap.autoUpdate=false;
      renderer.shadowMap.needsUpdate=false;
      renderer.setRenderTarget(target);
      renderer.clear();
      renderer.render(scene,mirror);
    } finally {
      renderer.setRenderTarget(oldTarget);
      renderer.shadowMap.autoUpdate=auto;
      renderer.shadowMap.needsUpdate=needs;
      sky.position.copy(savedSky);
    }
  };
}
