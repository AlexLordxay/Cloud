// «Швидкість світла», the first shot: the site's Sun close, the camera drifting in a little (0–8.4 s).
(() => {
  const ease = window.__ease, lerp = window.__lerp, D = Math.PI / 180;
  window.__sceneSetup = async (r, cfg) => {
    const s = r.state, sun = r.byId.sun;
    s.index = r.BODIES.indexOf(sun); s.mode = 'focus'; s.flight = null;
  };
  window.__recCam = () => {
    const r = window.__rec, V = r.THREE.Vector3, S = r.byId.sun, t = window.__vt() - (window.__t0 || 0);
    const C = S.world ? S.world.clone() : new V(0, 0, 0);
    const R = S.radius, k = Math.min(1, Math.max(0, t / 8.4)), e = ease(k);
    const az = lerp(-18, -8, e) * D, el = lerp(8, 4, e) * D, dist = lerp(6.2, 5.3, e);
    const pos = new V(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)).multiplyScalar(dist * R).add(C);
    const cam = r.camera;
    cam.position.copy(pos); cam.up.set(0, 1, 0); cam.lookAt(C); r.controls.target.copy(C);
    const near = Math.max(0.003, (dist - 1) * R * 0.3);
    if (Math.abs(cam.near - near) > near * 0.02) { cam.near = near; cam.updateProjectionMatrix(); }
    for (const x of r.BODIES) {
      if (x.orbitLine) x.orbitLine.visible = false;
      if (x !== S) { if (x.group) x.group.visible = false; if (x.mesh) x.mesh.visible = false; if (x.label) x.label.visible = false; }
    }
  };
})();
