// «Швидкість світла»: the site's Sun through a camera made in scenes/lightspeed/render.py (python3 render.py cams
// writes each scene's cams.json: per frame [o, target, up] in solar radii, Sun at 0, z up; fov). Frame i of a
// recording shows cams[i - i0]. Everything but the Sun is hidden (bodies, orbits, labels, the belts); with
// window.__hideSun the Sun goes too (lightspeed_flyb: the same flight without it, for its vanishing).
(() => {
  let CAMS = null;
  window.__sceneSetup = async (r, cfg) => {
    const s = r.state, sun = r.byId.sun;
    s.index = r.BODIES.indexOf(sun); s.mode = 'focus'; s.flight = null;
    CAMS = await (await fetch('/scene/cams.json')).json();
  };
  window.__recCam = () => {
    const r = window.__rec;
    if (!CAMS || !r) return;
    const V = r.THREE.Vector3, S = r.byId.sun, t = window.__vt() - (window.__t0 || 0);
    let j = Math.round(t * 30) - 1;                      // frame j is saved after the (j+1)-th step
    j = Math.max(0, Math.min(CAMS.cams.length - 1, j - CAMS.i0));
    const c = CAMS.cams[j], R = S.radius, C = S.world ? S.world.clone() : new V(0, 0, 0);
    const site = (x, y, z) => new V(x, z, -y);
    const cam = r.camera;
    cam.position.copy(site(c[0], c[1], c[2]).multiplyScalar(R).add(C));
    cam.up.copy(site(c[6], c[7], c[8]).normalize());
    const tg = site(c[3], c[4], c[5]).multiplyScalar(R).add(C);
    cam.lookAt(tg); r.controls.target.copy(tg);
    const dist = cam.position.distanceTo(C) / R;
    const near = Math.min(1.0, Math.max(0.003, (dist - 1) * R * 0.3));
    if (Math.abs(cam.near - near) > near * 0.02 || cam.fov !== c[9]) { cam.near = near; cam.fov = c[9]; cam.updateProjectionMatrix(); }
    for (const x of r.BODIES) {
      if (x.orbitLine) x.orbitLine.visible = false;
      if (x !== S) { if (x.group) x.group.visible = false; if (x.mesh) x.mesh.visible = false; if (x.label) x.label.visible = false; }
    }
    if (window.__hideSun && S.group) S.group.visible = false;
    for (const o of r.scene.children) if (o.isPoints && !o.material.vertexColors) o.visible = false;
  };
})();
