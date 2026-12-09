/* ============================================================
   The Wi-Fi survey car, as one pinned 3D stage.

   One canvas is fixed behind the page. Scroll position drives a
   single timeline: the car is assembled, comes apart, leaves the
   motor driver alone, the driver turns inside its safe yaw, each
   part takes its turn, then the car comes back together.

   Everything is real 3D. The car is one GLB with a named node per
   part (3d/glb/assembly-parts.glb), fetched after first paint so a
   slow connection still sees the page; until it lands, and for any
   part the file does not contain, labelled boxes at the real
   dimensions stand in and say so.
   ============================================================ */
(function () {
  'use strict';

  var canvas = document.getElementById('scene');
  var stageEl = document.getElementById('stage');
  var labelHost = document.getElementById('labels');
  var noteEl = document.getElementById('note');
  if (!canvas || !window.THREE) return;

  /* ---------- the parts, in build order (mm, y up) ---------- */
  var PARTS = [
    { id: 'chassis',  name: 'Chassis',         size: [161, 36, 126], pos: [0, 33, 0],     color: 0x24272b, nodes: ['chassis', 'caster'] },
    { id: 'motors',   name: 'Gear motors',     size: [73, 23, 37],   pos: [-28, 33, 53],  color: 0x3a3f45, nodes: ['motor_l', 'motor_r'] },
    { id: 'wheels',   name: 'Wheels',          size: [83, 65, 75],   pos: [-50, 33, 0],   color: 0x1a1c1f, nodes: ['wheel_l', 'wheel_r'] },
    { id: 'encoders', name: 'Wheel encoders',  size: [30, 30, 70],   pos: [-50, 33, 35],  color: 0x2f4a6b, nodes: ['encoder_disc_l', 'encoder_disc_r', 'encoder_sensor_l', 'encoder_sensor_r'] },
    { id: 'power',    name: '2 x 18650 + BMS', size: [78, 22, 85],   pos: [41, 29, 0],    color: 0x8a6a2f, nodes: ['battery_holder', 'cells', 'bms'] },
    { id: 'switch',   name: 'Power switch',    size: [14, 12, 9],    pos: [-62, 44, 0],   color: 0x1a1a1a, nodes: ['switch'] },
    { id: 'buck',     name: '5 V buck',        size: [46, 10, 21],   pos: [-51, 56, -46], color: 0x1d3b2a, nodes: ['buck'] },
    { id: 'esp32',    name: 'ESP32 board',     size: [52, 11, 25],   pos: [30, 56, 0],    color: 0x1d3b2a, nodes: ['esp32'] },
    { id: 'driver',   name: 'L298N driver',    size: [45, 18, 45],   pos: [-20, 60, 0],   color: 0x8e2433, nodes: ['board'], hero: true },
    { id: 'sonar',    name: 'HC-SR04',         size: [21, 20, 45],   pos: [53, 62, 0],    color: 0x1f3f6b, nodes: ['hcsr04'] },
    { id: 'mounts',   name: 'Snap-on mounts',  size: [120, 8, 105],  pos: [-23, 56, 0],   color: 0x3a3f45, nodes: ['mounts'] },
    { id: 'imu',      name: 'IMU breakout',    size: [22, 4, 16],    pos: [30, 68, -18],  color: 0x2b2f6b, nodes: ['mpu6050'] },
    { id: 'wires',    name: 'Jumper wires',    size: [40, 10, 30],   pos: [20, 70, 26],   color: 0x6b6b6b, nodes: ['jumpers'] }
  ];

  // The order the car is actually built in: the deck first, because every
  // other part bolts to it, and the wheels last. The walkthrough, the floating
  // labels, the numbered dots and the phone list all read their number from
  // this list, so they cannot drift apart.
  var BUILD = ['chassis', 'mounts', 'motors', 'driver', 'esp32', 'buck',
               'power', 'switch', 'encoders', 'wires', 'imu', 'sonar', 'wheels'];
  // Two per-part dials for the walkthrough only; the stack is untouched.
  // camLift raises the camera so a flat part is seen from above, where its top
  // face can catch a key light instead of being edge-on to it.
  // albedo lifts a near-black part's own colour while it is on the stand: the
  // deck is a flat acrylic plate whose real colour is unknown (the step says so
  // on the page), and a mid grey reads as a plate where black reads as a hole.
  var TURN = {
    chassis: { camLift: 2.6, albedo: 3.6 },
    wheels:  { camLift: 1.0, albedo: 1.4 }
  };
  PARTS.forEach(function (p) {
    p.no = BUILD.indexOf(p.id) + 1;
  });

  // How each part leaves the car. A real exploded view travels on a few clean
  // axes: the boards lift straight up, the deck lifts under them, and the drive
  // gear slides straight out along the axle, staying upright. layer 0 leaves
  // first, so the eye reads a machine coming apart rather than a bang.
  var MOVE = {
    chassis:  { ax: 'none', layer: 9, lift: 0 },
    driver:   { ax: 'y',    layer: 0, lift: 330 },
    imu:      { ax: 'y',    layer: 0, lift: 400 },
    wires:    { ax: 'y',    layer: 0, lift: 330 },
    esp32:    { ax: 'y',    layer: 0, lift: 262 },
    sonar:    { ax: 'y',    layer: 0, lift: 262 },
    power:    { ax: 'y',    layer: 1, lift: 196 },
    buck:     { ax: 'y',    layer: 1, lift: 196 },
    switch:   { ax: 'y',    layer: 1, lift: 196 },
    mounts:   { ax: 'y',    layer: 2, lift: 118 },
    motors:   { ax: 'axle', layer: 3, lift: 150 },
    encoders: { ax: 'axle', layer: 3, lift: 190 },
    wheels:   { ax: 'axle', layer: 3, lift: 250 }
  };
  var AXLE = new THREE.Vector3(0, 0, 1);
  var apartBox = null;

  var NOTE_PLACEHOLDER = 'Labelled boxes are placeholders for parts still being modelled';
  var NOTE_PARTIAL = '';   // every part on the page is modelled now
  var ASSEMBLY_URL = '3d/glb/assembly-parts.glb?v=f92e256';

  /* ---------- renderer, scene, camera ---------- */
  var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setClearColor(0x0b0b0c, 1);
  renderer.outputEncoding = THREE.sRGBEncoding;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.16;

  var scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x0b0b0c, 900, 1900);

  var camera = new THREE.PerspectiveCamera(34, 1, 1, 6000);
  camera.position.set(0, 230, 520);

  var rig = new THREE.Group();
  scene.add(rig);

  /* soft studio environment, so the metal has something to reflect */
  (function environment() {
    var c = document.createElement('canvas');
    c.width = 64; c.height = 128;
    var g = c.getContext('2d');
    var grd = g.createLinearGradient(0, 0, 0, 128);
    grd.addColorStop(0.0, '#3a3f47');
    grd.addColorStop(0.42, '#15171a');
    grd.addColorStop(0.55, '#0b0b0c');
    grd.addColorStop(1.0, '#101215');
    g.fillStyle = grd;
    g.fillRect(0, 0, 64, 128);
    g.fillStyle = 'rgba(255,246,232,0.95)';
    g.fillRect(4, 8, 26, 26);
    g.fillRect(38, 12, 16, 16);
    var tex = new THREE.CanvasTexture(c);
    tex.mapping = THREE.EquirectangularReflectionMapping;
    tex.encoding = THREE.sRGBEncoding;
    var pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromEquirectangular(tex).texture;
    tex.dispose();
    pmrem.dispose();
  })();

  // a soft halo behind the car: without it the black chassis disappears
  // into the black page and the silhouette is unreadable
  (function backdrop() {
    var c = document.createElement('canvas');
    c.width = c.height = 256;
    var g = c.getContext('2d');
    var grd = g.createRadialGradient(128, 128, 8, 128, 128, 126);
    grd.addColorStop(0.00, 'rgba(255,255,255,0.20)');
    grd.addColorStop(0.38, 'rgba(150,175,205,0.10)');
    grd.addColorStop(0.70, 'rgba(70,85,105,0.04)');
    grd.addColorStop(1.00, 'rgba(0,0,0,0)');
    g.fillStyle = grd;
    g.fillRect(0, 0, 256, 256);
    var t = new THREE.CanvasTexture(c);
    t.encoding = THREE.sRGBEncoding;
    var m = new THREE.Mesh(
      new THREE.PlaneGeometry(2400, 2400),
      new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, fog: false })
    );
    m.position.set(0, 140, -460);
    scene.add(m);
  })();

  var key = new THREE.DirectionalLight(0xfff3e2, 1.9);
  key.position.set(-180, 320, 220);
  scene.add(key);
  var fill = new THREE.DirectionalLight(0xcfe0ff, 0.45);
  fill.position.set(240, 120, -160);
  scene.add(fill);
  var rim = new THREE.DirectionalLight(0xffffff, 1.15);
  rim.position.set(0, 300, -430);
  scene.add(rim);
  // the parts under the deck are near-black on a near-black background, so
  // raising the light level does nothing; a low grazing light from behind
  // separates their silhouettes instead, and comes up as they spread
  var lowRim = new THREE.DirectionalLight(0xd6e2ff, 0.0);
  lowRim.position.set(120, -220, 460);
  scene.add(lowRim);
  // the walkthrough has its own key and rim: a near-black part on a near-black
  // page still has to show its edges, and the same light has to work for the
  // tyres on the last step
  var pool = null;
  (function turntablePool() {
    var c = document.createElement('canvas');
    c.width = c.height = 256;
    var g = c.getContext('2d');
    var grd = g.createRadialGradient(128, 128, 4, 128, 128, 126);
    grd.addColorStop(0.00, 'rgba(158,174,196,0.62)');
    grd.addColorStop(0.34, 'rgba(116,130,150,0.30)');
    grd.addColorStop(0.68, 'rgba(64,74,88,0.11)');
    grd.addColorStop(1.00, 'rgba(0,0,0,0)');
    g.fillStyle = grd;
    g.fillRect(0, 0, 256, 256);
    var t = new THREE.CanvasTexture(c);
    t.encoding = THREE.sRGBEncoding;
    pool = new THREE.Mesh(
      new THREE.PlaneGeometry(560, 560),
      new THREE.MeshBasicMaterial({ map: t, transparent: true, opacity: 0, depthWrite: false, fog: false })
    );
    pool.visible = false;
    scene.add(pool);
  })();
  var ttKey = new THREE.DirectionalLight(0xfff4e4, 0.0);
  scene.add(ttKey);
  var ttRim = new THREE.DirectionalLight(0xd8e6ff, 0.0);
  scene.add(ttRim);
  scene.add(new THREE.HemisphereLight(0x46505c, 0x0a0b0c, 0.95));

  /* ---------- build the objects ---------- */
  var groups = {};        // id -> THREE.Object3D
  var labels = {};        // id -> element
  var driverHome = new THREE.Group();  // holds the real board
  var ready = false;

  function placeholderMaterial(color) {
    return new THREE.MeshStandardMaterial({
      color: color, roughness: 0.62, metalness: 0.18,
      transparent: true, opacity: 0.9
    });
  }

  PARTS.forEach(function (p) {
    var g = new THREE.Group();
    g.userData.part = p;
    var mesh;
    if (p.real) {
      mesh = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), placeholderMaterial(p.color));
      mesh.visible = false;               // replaced by the GLB when it lands
    } else {
      mesh = new THREE.Mesh(new THREE.BoxGeometry(p.size[0], p.size[1], p.size[2]), placeholderMaterial(p.color));
      mesh.userData.placeholder = true;
    }
    g.add(mesh);
    g.userData.placeholders = [mesh];
    g.position.set(p.pos[0], p.pos[1], p.pos[2]);
    rig.add(g);
    groups[p.id] = g;

    var el = document.createElement('div');
    el.className = 'lab';
    el.innerHTML = '<b>' + p.no + ' ' + p.name + '</b>' + (p.real ? '' : '<span class="ph">placeholder</span>');
    el.style.fontSize = '15px';
    labelHost.appendChild(el);
    labels[p.id] = el;
  });

  /* a phone cannot hold thirteen floating labels around the car at 390 px, so
     below 640 px the parts carry a numbered dot and one numbered line per
     part sits under the stage: nothing can overflow or collide there */
  var anchorBox = new THREE.Box3();
  var dots = {};
  var labW = {};   // measured label size, so the stagger spaces by real size
  var labH = {};
  function measureLabW() {
    for (var lid in labels) {
      labW[lid] = labels[lid].offsetWidth || Math.round(labels[lid].textContent.length * 7.2 + 18);
      labH[lid] = labels[lid].offsetHeight || 30;
    }
  }
  var listEl = document.createElement('ol');
  listEl.className = 'lablist';
  listEl.setAttribute('aria-hidden', 'true');
  PARTS.forEach(function (p, i) {
    var d = document.createElement('div');
    d.className = 'dot';
    d.textContent = String(p.no);
    labelHost.appendChild(d);
    dots[p.id] = d;
    var li = document.createElement('li');
    li.innerHTML = '<b>' + p.no + '</b><span>' + p.name + '</span>';
    listEl.appendChild(li);
  });
  document.getElementById('stage').appendChild(listEl);
  var listItems = [].slice.call(listEl.children);
  var listCur = -2;

  /* the assembled car: one GLB, one named node per part */
  var assemblyState = 'idle';
  (function loadAssembly() {
    var loader = new THREE.GLTFLoader();
    var started = false;
    function fail(why) {
      if (assemblyState === 'ready') return;
      assemblyState = 'failed';
      document.body.dataset.assembly = 'failed:' + why;
      // the labelled boxes stay, and the page keeps working
      noteEl.textContent = NOTE_PLACEHOLDER;
      draw(progress());
    }
    function start() {
      if (started) return;
      started = true;
      assemblyState = 'loading';
      var timer = setTimeout(function () { fail('timeout'); }, 15000);
      loader.load(ASSEMBLY_URL, function (gltf) {
        clearTimeout(timer);
        if (assemblyState === 'failed') return;
        var root = gltf.scene;
        root.updateMatrixWorld(true);
        var missing = [];
        PARTS.forEach(function (part) {
          if (!part.nodes) return;
          var outer = new THREE.Group();
          var inner = new THREE.Group();
          outer.add(inner);
          var box = new THREE.Box3();
          var single = 0;   // the largest piece, not the pair: two wheels are
                            // one part but each wheel has to fill the frame
          part.nodes.forEach(function (nm) {
            var src = root.getObjectByName(nm);
            if (!src) return;
            var c = src.clone(true);
            // bake the node's world transform into the clone: clone() already
            // carries the node's own local transform, so applyMatrix4 on top of
            // that applies it twice and throws parts out of place
            c.matrix.copy(src.matrixWorld);
            c.matrix.decompose(c.position, c.quaternion, c.scale);
            inner.add(c);
            box.expandByObject(c);
            var cb = new THREE.Box3().setFromObject(c).getSize(new THREE.Vector3());
            single = Math.max(single, cb.x, cb.y, cb.z);
          });
          if (box.isEmpty()) { missing.push(part.id); return; }
          var centre = box.getCenter(new THREE.Vector3());
          var size = box.getSize(new THREE.Vector3());
          // the part now sits where the model puts it, at its modelled size
          part.pos = [centre.x * 1000, centre.y * 1000, centre.z * 1000];
          part.size = [size.x * 1000, size.y * 1000, size.z * 1000];
          // a board is flat: much thinner than it is wide or deep
          part.flat = part.size[1] < 0.55 * Math.max(part.size[0], part.size[2]);
          // a part made of two pieces is sized on its largest piece, but the
          // pair still has to fit the frame
          var pair = Math.max(part.size[0], part.size[1], part.size[2]);
          // a bundle of wires is a line, not a solid: sized on its 20 cm span it
          // reads as a scratch in the frame. A line-like part is sized on its
          // middle dimension instead, so it carries the weight of a board.
          var dims = [part.size[0], part.size[1], part.size[2]].sort(function (a, b) { return a - b; });
          var lineLike = dims[2] > 1.6 * dims[1] && dims[1] > 4 * dims[0];
          var ref = lineLike ? dims[1] : Math.max(single * 1000, 0.60 * pair);
          part.display = 46 / Math.max(0.001, ref);
          inner.position.copy(centre).multiplyScalar(-1);   // geometry centred on its own group
          outer.scale.setScalar(1000);                      // the file is in metres
          var g = groups[part.id];
          (g.userData.placeholders || []).forEach(function (m) { g.remove(m); });
          g.userData.placeholders = [];
          g.add(outer);
          g.position.set(part.pos[0], part.pos[1], part.pos[2]);
          part.model = outer;
          labels[part.id].innerHTML = '<b>' + part.name + '</b>';
        });
        // the deck and the tyres are near-black on a near-black background, so
        // raising the light does nothing; lift their own albedo just enough that
        // the plate and the tread read as surfaces. Materials are cloned so no
        // other part changes.
        var liftMat = function (grp, mul, rough, glow) {
          if (!grp) return;
          grp.traverse(function (o) {
            if (!o.isMesh || !o.material) return;
            var arr = Array.isArray(o.material), list = arr ? o.material : [o.material];
            list.forEach(function (mm, mi) {
              var c = mm.clone();
              if (c.color) c.color.multiplyScalar(mul);
              if (c.roughness !== undefined) c.roughness = Math.min(c.roughness, rough);
              if (c.metalness !== undefined) c.metalness = Math.max(c.metalness, 0.1);
              if (glow && c.emissive) { c.emissive = new THREE.Color(glow); c.emissiveIntensity = 1; }
              if (arr) o.material[mi] = c; else o.material = c;
            });
          });
        };
        liftMat(groups.chassis, 2.4, 0.62, 0x14161a);
        liftMat(groups.wheels, 2.2, 0.55, 0x0c0d10);
        PARTS.forEach(function (p) {
          if (!p.model || !p.model.children[0]) return;
          p.model.children[0].children.forEach(function (c) {
            c.userData.q0 = c.quaternion.clone();
            c.userData.p0 = c.position.clone();
          });
        });
        // every part gets its own materials, so fading one part into the next
        // cannot fade a material it shares with another
        PARTS.forEach(function (p) {
          var grp = groups[p.id];
          var mats = [];
          grp.traverse(function (o) {
            if (!o.isMesh || !o.material) return;
            var arr = Array.isArray(o.material), list = arr ? o.material : [o.material];
            var out = list.map(function (mm) {
              var c = mm.clone(); c.transparent = false; c.opacity = 1;
              c.userData.c0 = c.color.clone();
              return c;
            });
            if (arr) o.material = out; else o.material = out[0];
            out.forEach(function (c) { if (mats.indexOf(c) < 0) mats.push(c); });
          });
          p.mats = mats;
        });
        // the axle is the line through the two wheels: the drive gear leaves
        // along it, so the wheels come off sideways instead of fanning out
        var wl = root.getObjectByName('wheel_l'), wr = root.getObjectByName('wheel_r');
        if (wl && wr) {
          var cl = new THREE.Box3().setFromObject(wl).getCenter(new THREE.Vector3());
          var cr = new THREE.Box3().setFromObject(wr).getCenter(new THREE.Vector3());
          AXLE.copy(cl).sub(cr); AXLE.y = 0;
          if (AXLE.lengthSq() > 1e-9) AXLE.normalize();
        }
        var carC = new THREE.Vector3();
        PARTS.forEach(function (p) { carC.x += p.pos[0]; carC.y += p.pos[1]; carC.z += p.pos[2]; });
        carC.multiplyScalar(1 / PARTS.length);
        PARTS.forEach(function (p) {
          var d = new THREE.Vector3(p.pos[0] - carC.x, 0, p.pos[2] - carC.z);
          p.side = d.dot(AXLE) >= 0 ? 1 : -1;
        });
        measureApart();
        assemblyState = 'ready';
        document.body.dataset.assembly = 'ready';
        document.body.dataset.missing = missing.join(',') || 'none';
        noteEl.textContent = NOTE_PARTIAL;
        measureLabW();
        draw(progress());
      }, undefined, function (err) { fail((err && err.message) || 'error'); });
    }
    // never block the first paint on 5 MB: boxes render immediately, the car
    // swaps in when it arrives, and a slow connection keeps the boxes
    if ('requestIdleCallback' in window) requestIdleCallback(start, { timeout: 1200 });
    else setTimeout(start, 600);
  })();

  /* ---------- timeline ---------- */
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };
  function smooth(a, b, x) {
    var t = clamp((x - a) / (b - a), 0, 1);
    return t * t * (3 - 2 * t);
  }
  function mix(a, b, t) { return a + (b - a) * t; }
  // one part's whole opacity, set on its own cloned materials: a part leaves
  // by dissolving into the next one rather than by being switched off
  function setAlpha(grp, a, boost) {
    var p = grp.userData.part;
    if (!p || !p.mats) return;
    var opaque = a >= 0.999;
    var b = boost || 1;
    for (var i = 0; i < p.mats.length; i++) {
      var m = p.mats[i];
      m.opacity = a;
      if (m.transparent !== !opaque) { m.transparent = !opaque; m.needsUpdate = true; }
      m.depthWrite = a > 0.55;
      // on the turntable a near-black part gets its own albedo lifted, so the
      // plate and the tyres read as surfaces instead of holes
      if (m.userData.c0) m.color.copy(m.userData.c0).multiplyScalar(b);
    }
  }
  // a small overshoot at the end of a part's travel, so it arrives instead of
  // stopping dead
  function backOut(t) { var s = 1.18; t = t - 1; return t * t * ((s + 1) * t + s) + 1; }

  // camera presets, in mm, named by what the car is doing rather than by a
  // scroll number: the phase boundaries are measured from the real chapter
  // positions on the page, so the camera is placed from them too
  var CAM = {
    rest:   { cam: [0, 180, 420], tgt: [0, 26, 0], yaw: -24 },
    settle: { cam: [0, 172, 400], tgt: [0, 26, 0], yaw: -18 },
    wide:   { cam: [0, 350, 690], tgt: [0, 34, 0], yaw: -22 },
    deck:   { cam: [0, 165, 380], tgt: [0, 16, 0], yaw: -16 },
    board:  { cam: [0, 120, 265], tgt: [0, 2, 0],  yaw: -12 },
    part:   { cam: [0, 80, 215],  tgt: [0, 0, 0],  yaw: -16 },
    end:    { cam: [0, 215, 480], tgt: [0, 26, 0], yaw: -10 },
    close:  { cam: [0, 245, 525], tgt: [0, 26, 0], yaw: -22 }
  };
  var KF = [];
  function buildKF() {
    var a = PH.apart[0], b = PH.apart[1], e = PH.comp[0], f = PH.comp[1], g = PH.end[0];
    var at = function (p, k) {
      return { p: p, cam: k.cam.slice(), tgt: k.tgt.slice(), yaw: k.yaw };
    };
    KF = [
      at(0, CAM.rest),
      at(Math.min(a * 0.5, 0.05), CAM.settle),
      at(a + (b - a) * 0.6, CAM.wide),
      at(b - 0.004, CAM.deck),
      // one camera for the whole walkthrough: it never moves between steps, so
      // a part can never change size as the page scrolls past it
      at(e + 0.88 * (PH.comp[1] - PH.comp[0]) / PARTS.length, CAM.part),
      at(f - 0.008, CAM.part),
      at(Math.min(f + (g - f) * 0.45, g), CAM.end),
      at(1, CAM.close)
    ];
  }

  function sampleKF(p) {
    var i = 0;
    while (i < KF.length - 2 && p > KF[i + 1].p) i++;
    var a = KF[i], b = KF[i + 1];
    var t = smooth(a.p, b.p, p);
    return {
      cam: [mix(a.cam[0], b.cam[0], t), mix(a.cam[1], b.cam[1], t), mix(a.cam[2], b.cam[2], t)],
      tgt: [mix(a.tgt[0], b.tgt[0], t), mix(a.tgt[1], b.tgt[1], t), mix(a.tgt[2], b.tgt[2], t)],
      yaw: mix(a.yaw, b.yaw, t)
    };
  }

  var PH = { apart: [0.07, 0.24], comp: [0.24, 0.86], end: [0.90, 1.0] };

  function measurePhases() {
    var secs = [].slice.call(document.querySelectorAll('main#film .ch'));
    if (secs.length < 6) return;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    if (max <= 0) return;
    var at = function (i) { return clamp(secs[i].offsetTop / max, 0, 1); };
    var idx = {};
    secs.forEach(function (s, i) {
      var k = s.getAttribute('data-chapter');
      if (k && idx[k] === undefined) idx[k] = i;
    });
    if (idx.apart === undefined || idx.intro === undefined ||
        idx.step === undefined || idx.how === undefined || idx.uses === undefined) return;
    var nSteps = 0;
    secs.forEach(function (s) { if (s.getAttribute('data-chapter') === 'step') nSteps++; });
    if (!nSteps) return;
    var s0 = at(idx.step), sh = at(idx.how);
    var step = (sh - s0) / nSteps;
    PH.apart = [at(idx.apart) - 0.02, at(idx.intro)];
    // a part is at its clearest where its own copy is centred on the screen, so
    // each part's window is centred on its chapter rather than starting there
    PH.comp = [s0 - 0.62 * step, sh - 0.38 * step];
    PH.end = [at(idx.uses), 1];
  }

  PARTS.forEach(function (p) {
    var longest = Math.max(p.size[0], p.size[1], p.size[2]);
    p.display = 46 / longest;
  });

  function componentIndex(p) {
    if (p < PH.comp[0] || p > PH.comp[1]) return -1;
    var t = (p - PH.comp[0]) / (PH.comp[1] - PH.comp[0]);
    return clamp(Math.floor(t * PARTS.length), 0, PARTS.length - 1);
  }

  function progress() {
    var doc = document.documentElement;
    var max = doc.scrollHeight - window.innerHeight;
    return max > 0 ? clamp(window.scrollY / max, 0, 1) : 0;
  }

  /* ---------- draw one frame for a scroll position ---------- */
  var tmpV = new THREE.Vector3();
  var tmpV2 = new THREE.Vector3();
  var qTurn = new THREE.Quaternion();
  var UP = new THREE.Vector3(0, 1, 0);
  var viewFit = 1;   // a tall phone screen needs the camera further back
  var narrow = false;  // under 640 px: numbered dots and a list, not labels
  var arrived = false;  // every part has finished travelling this frame
  var STAGE_POS = {};
  window.STAGE_POS = STAGE_POS;
  var sceneBox = new THREE.Box3();
  var fitCentre = new THREE.Vector3();

  // distance at which a box fills the part of the frame the stage may use
  // the box the car has to live in: on a wide screen the left half carries
  // the chapter copy, on a phone the car keeps the top two thirds
  function stageBoxPx(spread) {
    var w = window.innerWidth, h = window.innerHeight;
    if (w < 900) {
      // a phone: the whole car is wide and short, so it can sit low, close to
      // the copy under it; once the parts spread they need the top of the
      // screen and a clear run down to the numbered list
      var s = clamp(spread || 0, 0, 1);
      return { x0: w * 0.04, x1: w * 0.96,
               y0: h * (0.18 - 0.08 * s), y1: h * (0.66 - 0.08 * s) };
    }
    return { x0: w * 0.44, x1: w * 0.96, y0: h * 0.12, y1: h * 0.88 };
  }

  function fitBox(box, dir, spread) {
    var w = window.innerWidth, h = window.innerHeight;
    var sb = stageBoxPx(spread);
    var tgt = box && !box.isEmpty() ? box.getCenter(fitCentre).clone() : new THREE.Vector3(0, 26, 0);
    if (!box || box.isEmpty()) return { centre: tgt, distance: 460 };

    var vHalf = THREE.MathUtils.degToRad(camera.fov * 0.5);
    var focal = (h * 0.5) / Math.tan(vHalf);
    var radius = box.getBoundingSphere(new THREE.Sphere()).radius;
    var distance = (radius * focal) / Math.min(sb.x1 - sb.x0, sb.y1 - sb.y0) * 1.2;

    var cx = (sb.x0 + sb.x1) * 0.5, cy = (sb.y0 + sb.y1) * 0.5;
    // a phone has the height for a bigger car: let it fill more of its box
    // instead of leaving a band of empty stage under it
    // the extra fill is only for the whole car: a single part on its own beat
    // is scaled to the stage already and would be cropped if it grew too
    var fill = w < 900 ? 1 + 0.12 * (1 - clamp(spread || 0, 0, 1)) : 1;
    var boxW = (sb.x1 - sb.x0) * 0.5 * fill, boxH = (sb.y1 - sb.y0) * 0.5 * fill;
    var right = new THREE.Vector3(), up = new THREE.Vector3();
    var v = new THREE.Vector3();

    // fit and centre by what the parts actually cover on screen, not by a
    // bounding sphere, which overstates a flat car and leaves it small
    for (var pass = 0; pass < 6; pass++) {
      camera.position.copy(tgt).addScaledVector(dir, distance);
      camera.lookAt(tgt);
      camera.updateMatrixWorld(true);
      camera.matrixWorldInverse.copy(camera.matrixWorld).invert();

      var minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9;
      // measure the union of the parts' own boxes. One box around everything is
      // much wider than the parts themselves once they spread in depth, and that
      // overstatement is what kept the camera so far back that the phone frame
      // read as a dark cluster.
      var measured = false;
      PARTS.forEach(function (part) {
        var pg = groups[part.id];
        if (!pg || !pg.visible) return;
        pg.updateWorldMatrix(true, true);
        var pb = new THREE.Box3().setFromObject(pg);
        if (pb.isEmpty()) return;
        measured = true;
        for (var ci = 0; ci < 8; ci++) {
          v.set(ci & 1 ? pb.max.x : pb.min.x,
                ci & 2 ? pb.max.y : pb.min.y,
                ci & 4 ? pb.max.z : pb.min.z).project(camera);
          var qx = (v.x * 0.5 + 0.5) * w, qy = (-v.y * 0.5 + 0.5) * h;
          if (qx < minX) minX = qx;
          if (qx > maxX) maxX = qx;
          if (qy < minY) minY = qy;
          if (qy > maxY) maxY = qy;
        }
      });
      if (!measured) {
        for (var i = 0; i < 8; i++) {
          v.set(i & 1 ? box.max.x : box.min.x,
                i & 2 ? box.max.y : box.min.y,
                i & 4 ? box.max.z : box.min.z).project(camera);
          var px = (v.x * 0.5 + 0.5) * w, py = (-v.y * 0.5 + 0.5) * h;
          if (px < minX) minX = px;
          if (px > maxX) maxX = px;
          if (py < minY) minY = py;
          if (py > maxY) maxY = py;
        }
      }
      var halfW = (maxX - minX) * 0.5, halfH = (maxY - minY) * 0.5;
      distance *= Math.max(halfW / boxW, halfH / boxH);

      var sx = (minX + maxX) * 0.5, sy = (minY + maxY) * 0.5;
      var perPx = (2 * distance * Math.tan(vHalf)) / h;
      right.setFromMatrixColumn(camera.matrixWorld, 0);
      up.setFromMatrixColumn(camera.matrixWorld, 1);
      tgt.addScaledVector(right, (sx - cx) * perPx);
      tgt.addScaledVector(up, -(sy - cy) * perPx);
    }
    return { centre: tgt, distance: distance };
  }

  // the box the parts occupy once they are all fully out. Measured once from
  // the geometry at rest plus each part's travel, so the camera can be framed
  // from the exploded state and then held still instead of chasing the parts.
  function measureApart() {
    var box = new THREE.Box3(), tmp = new THREE.Box3(), off = new THREE.Vector3();
    PARTS.forEach(function (part) {
      var g = groups[part.id], mv = MOVE[part.id];
      if (!g || !mv || !mv.lift) return;
      g.updateMatrixWorld(true);
      tmp.setFromObject(g);
      if (tmp.isEmpty()) return;
      off.set(0, 0, 0);
      if (mv.ax === 'y') off.set(0, mv.lift, 0);
      else if (mv.ax === 'axle') off.copy(AXLE).multiplyScalar((part.side || 1) * mv.lift);
      tmp.translate(off);
      box.union(tmp);
    });
    apartBox = box.isEmpty() ? null : box;
  }

  function draw(p) {
    var k = sampleKF(p);

    // how far the parts are scattered, and how far through the walkthrough we
    // are: thirteen steps, each with the same scroll distance
    var apartSpan = PH.apart[1] - PH.apart[0];
    var explode = smooth(PH.apart[0], PH.apart[1], p);
    var L = (PH.comp[1] - PH.comp[0]) / PARTS.length;
    // the car goes back together after the last step, over the same scroll
    // distance it came apart in
    var retStart = PH.comp[1] + 0.02 * L;
    var retEnd = Math.min(retStart + apartSpan, 0.975);
    var ret = smooth(retStart, retEnd, p);
    var hand = smooth(retStart, retStart + 0.30 * (retEnd - retStart), p);
    var minE = 1;
    var comp = componentIndex(p);

    // the floating labels belong to the exploded stack: they leave as step 1
    // arrives, because from there on the copy names the part
    var labelFade = 1 - smooth(PH.comp[0] + 0.10 * L, PH.comp[0] + 0.42 * L, p);
    // and the stack itself dissolves over the same window, so no part is
    // switched off in a single frame: the deck becomes the first turntable
    // part while the rest of the stack fades away
    var stackFade = 1 - smooth(PH.comp[0] + 0.10 * L, PH.comp[0] + 0.42 * L, p);

    var anyPart = false;
    var camLift = 0, camLiftW = 0;
    var pending = [];
    var pendingDots = [];
    var labelQueue = [];
    sceneBox.makeEmpty();

    PARTS.forEach(function (part, i) {
      var g = groups[part.id];
      // the walkthrough runs in build order, which is not the order the parts
      // are stored in: each step belongs to the part whose number it is
      var wi = (part.no || i + 1) - 1;
      var base = new THREE.Vector3(part.pos[0], part.pos[1], part.pos[2]);
      var mv = MOVE[part.id] || { ax: 'none', layer: 9, lift: 0 };
      var outHome = new THREE.Vector3();
      if (mv.ax === 'y') outHome.set(0, mv.lift, 0);
      else if (mv.ax === 'axle') outHome.copy(AXLE).multiplyScalar((part.side || 1) * mv.lift);

      // layered departure: boards first, then the modules, then the deck, then
      // the drive gear
      var d0 = PH.apart[0] + mv.layer * 0.10 * apartSpan;
      var outE = clamp(backOut(smooth(d0, Math.min(PH.apart[1], d0 + 0.60 * apartSpan), p)), 0, 1.04);
      if (mv.lift > 0 && outE < minE) minE = outE;

      // the walkthrough: every part owns one equal slice, and it is on screen
      // a little either side of that slice, so one part is leaving as the next
      // one arrives
      var C = PH.comp[0] + (wi + 0.62) * L;  // where this part is at its clearest
      var A = C - 0.62 * L;                  // it starts arriving
      var B = C + 0.62 * L;                  // it has gone
      // the handover is travel, not a dissolve: each part rises into the frame
      // from below and leaves upward and back, and it is opaque for the whole
      // time it is inside the frame, so two parts are never half-seen in the
      // same place at once
      // the incoming part travels faster than the outgoing one, so when it is
      // half way in the outgoing part is still well inside the frame
      var inT = (wi === 0) ? 1 : smooth(A, A + 0.22 * L, p);
      var outT = smooth(B - 0.34 * L, B, p);
      var live = smooth(A, A + 0.10 * L, p) * (1 - smooth(B - 0.12 * L, B, p));
      var turn = clamp((p - A) / (B - A), 0, 1);
      // only the deck comes out of the stack; every other part simply arrives
      var sFromStack = (wi === 0) ? smooth(A, A + 0.34 * L, p) : 1;

      var pos = base.clone().addScaledVector(outHome, outE * (1 - ret));
      // in from the bottom left, out to the top right: at the boundary both
      // parts are on screen, each in its own corner, and neither is see-through
      // both cross in the half of the frame the copy leaves free: one low and
      // central, one high and further out
      tmpV2.set((narrow ? 34 : 62) * (1 - inT) + (narrow ? 52 : 95) * outT,
                -70 * (1 - inT) + (narrow ? 58 : 80) * outT,
                 50 * (1 - inT) - 50 * outT);
      pos.lerp(tmpV2, sFromStack * (1 - hand));
      var scale = mix(1, part.display, sFromStack);
      // the turn is phased so the part is never dead-on where its copy is read:
      // it enters at about -11 degrees, passes 17 at the middle and leaves at 46
      var rotY = (mix(-0.55, 0.45, turn) + 0.35) * sFromStack;
      var rotX = (part.flat ? 0.62 : 0.12) * sFromStack;

      // opacity: in the stack, on its own turntable, or in the closing car
      var stackHold = (wi === 0 && p < A + 0.30 * L) ? 1 : stackFade;
      var alpha = Math.max(live, stackHold);
      if (ret > 0) alpha = Math.max(alpha * (1 - ret), hand);
      if (alpha < 0.004) alpha = 0;
      var tw = TURN[part.id] || {};
      setAlpha(g, alpha, 1 + (tw.albedo || 0.95) * live);
      g.visible = alpha > 0.004;

      // on a phone the copy sits in the bottom third, so a pair of wheels is
      // drawn closer together while it is on the stand: neither wheel can then
      // pass behind the words on its way in
      if (narrow && part.model && part.model.children[0] &&
          part.model.children[0].children.length > 1) {
        var pk = mix(1, 0.58, live);
        part.model.children[0].children.forEach(function (c) {
          if (!c.userData.p0) return;
          c.position.copy(c.userData.p0).multiplyScalar(pk);
        });
      }
      var tw2 = TURN[part.id];
      if (tw2 && tw2.camLift && live > 0.02) { camLift += tw2.camLift * live; camLiftW += live; }
      g.position.copy(pos);
      g.scale.setScalar(scale);
      g.rotation.set(rotX, rotY, 0);
      if (g.visible) { anyPart = true; sceneBox.expandByObject(g); }

      // labels: only while the parts are spread out, never during a step
      var el = labels[part.id];
      var dot = dots[part.id];
      var showLabel = g.visible && comp < 0 && arrived && labelFade > 0.02;
      if (showLabel) {
        labelQueue.push({ id: part.id, g: g, el: el, dot: dot });
      } else {
        el.classList.remove('on');
        el.style.opacity = '0';
        dot.classList.remove('on');
        dot.style.opacity = '0';
      }
    });

    // yaw swings the camera around the car, so it is never seen dead-on flat
    var tgtV = new THREE.Vector3(k.tgt[0], k.tgt[1], k.tgt[2]);
    var offV = new THREE.Vector3(k.cam[0] - k.tgt[0], k.cam[1] - k.tgt[1], k.cam[2] - k.tgt[2]);
    offV.applyAxisAngle(UP, THREE.MathUtils.degToRad(k.yaw));
    var kfDist = offV.length();
    offV.normalize();

    // then pull back far enough that everything on screen sits inside the
    // stage's own box: the car never crops, and never runs into the copy
    // the walkthrough runs on one fixed camera preset: it takes over as the
    // stack dissolves and then never moves between steps
    var wStep = smooth(PH.comp[0] + 0.10 * L, PH.comp[0] + 0.60 * L, p);
    var spreadAmt = clamp(Math.max(explode, comp >= 0 ? 1 : 0) * (1 - ret), 0, 1);
    lowRim.intensity = 3.4 * spreadAmt;
    var fit = fitBox(anyPart ? sceneBox : null, offV, spreadAmt);
    // while the parts are apart the frame is set from the fully exploded box
    // and held: a camera driven by the moving parts is what made it pump
    if (p > PH.apart[0] - 0.01 && p < PH.comp[0] + 0.90 * L && apartBox) {
      var af = fitBox(apartBox, offV, 1);
      var wHold = smooth(PH.apart[0] - 0.01, PH.apart[0] + 0.05, p) * (1 - wStep);
      fit = { centre: fit.centre.clone().lerp(af.centre, wHold),
              distance: mix(fit.distance, af.distance, wHold) };
    }
    var camPos = fit.centre.clone().addScaledVector(offV, fit.distance);
    var camTgt = fit.centre.clone();
    // the walkthrough runs on one fixed camera preset instead: the part turns
    // on the spot and the frame never breathes
    if (wStep > 0.001) {
      var stepPos = tgtV.clone().addScaledVector(offV, kfDist * (narrow ? 1.2 : 1));
      if (camLiftW > 0.001) {
        // raise the eye but keep the distance, so the part does not shrink as
        // the camera climbs
        stepPos.y = tgtV.y + (stepPos.y - tgtV.y) * (camLift / camLiftW);
        tmpV2.copy(stepPos).sub(tgtV).setLength(kfDist * (narrow ? 1.2 : 1));
        stepPos.copy(tgtV).add(tmpV2);
      }
      camPos.lerp(stepPos, wStep);
      camTgt.lerp(tgtV, wStep);
    }
    camera.position.copy(camPos);
    camera.lookAt(camTgt);
    // a key from the camera's upper left and a rim from behind the part, both
    // only while a part is on its turntable
    ttKey.intensity = 2.4 * wStep;
    ttKey.position.copy(camPos).add(new THREE.Vector3(-170, 240, 90));
    ttRim.intensity = 4.2 * wStep;
    ttRim.position.copy(camPos).multiplyScalar(-1).normalize().multiplyScalar(600)
      .add(new THREE.Vector3(-70, 200, 0));
    // the pool sits behind the part, on the camera's own axis, so every step
    // gets the same silhouette and the page stays dark around it
    pool.visible = wStep > 0.01;
    if (pool.visible) {
      pool.material.opacity = 0.9 * wStep;
      tmpV2.copy(camera.position).sub(camTgt).normalize();
      pool.position.copy(camTgt).addScaledVector(tmpV2, -260);
      pool.quaternion.copy(camera.quaternion);
    }

    // project the parts with the camera this frame actually uses, then place
    // the labels and dots against that view
    labelQueue.forEach(function (q) {
      anchorBox.setFromObject(q.g);
      anchorBox.getCenter(tmpV);
      tmpV.project(camera);
      var x = (tmpV.x * 0.5 + 0.5) * window.innerWidth;
      var y = (-tmpV.y * 0.5 + 0.5) * window.innerHeight;
      var onScreen = tmpV.z < 1 && x > 20 && x < window.innerWidth - 20 && y > 20 && y < window.innerHeight - 20;
      STAGE_POS[q.id] = [Math.round(x), Math.round(y)];
      if (narrow) {
        var ddx0 = x - window.innerWidth * 0.5, ddy0 = y - window.innerHeight * 0.30;
        var dl0 = Math.sqrt(ddx0 * ddx0 + ddy0 * ddy0) || 1;
        q.dot.style.opacity = labelFade.toFixed(3);
        q.dot.classList.toggle('on', onScreen);
        pendingDots.push({ el: q.dot, x: x, y: y,
                           ax: x + (ddx0 / dl0) * 34, ay: y + (ddy0 / dl0) * 34 });
      } else {
        pending.push({ el: q.el, id: q.id, x: x, y: y, w: labW[q.id] || 130,
                       lx: x, ly: y, on: onScreen });
      }
    });

    // Labels live outside the car. Each one goes to the nearest free slot
    // around its part: clear of every part's screen box, clear of the chapter
    // copy, and clear of every label already placed. A coarse grid sweep is the
    // last resort, so a label can never end up sitting on the geometry.
    if (pending.length) {
      var prs = partRects();
      var obs = prs.slice();
      [].slice.call(document.querySelectorAll('.ch-in')).forEach(function (el) {
        var op = parseFloat(el.style.opacity || '1');
        if (op < 0.06) return;
        var r0 = el.getBoundingClientRect();
        if (r0.width < 4 || r0.height < 4) return;
        obs.push({ id: 'text', x0: r0.left, y0: r0.top, x1: r0.right, y1: r0.bottom });
      });

      var placed = [], dbg = [];
      var clearAt = function (lx, ly, w, h) {
        if (lx - w / 2 < 10 || lx + w / 2 > window.innerWidth - 10) return false;
        if (ly - h / 2 < 10 || ly + h / 2 > window.innerHeight * 0.80) return false;
        for (var oi = 0; oi < obs.length; oi++) {
          var p = obs[oi];
          if (lx + w / 2 > p.x0 - 8 && lx - w / 2 < p.x1 + 8 &&
              ly + h / 2 > p.y0 - 8 && ly - h / 2 < p.y1 + 8) return false;
        }
        for (var pj = 0; pj < placed.length; pj++) {
          var b = placed[pj];
          if (Math.abs(lx - b.lx) < (w + b.w) / 2 + 8 &&
              Math.abs(ly - b.ly) < (h + b.h) / 2 + 6) return false;
        }
        return true;
      };

      var ccx = 0, ccy = 0;
      prs.forEach(function (p) { ccx += (p.x0 + p.x1) / 2; ccy += (p.y0 + p.y1) / 2; });
      if (prs.length) { ccx /= prs.length; ccy /= prs.length; }
      else { ccx = window.innerWidth * 0.72; ccy = window.innerHeight * 0.46; }

      pending.sort(function (a, b) { return (b.w * b.w) - (a.w * a.w); });
      pending.forEach(function (a1) {
        var w = a1.w, h = labH[a1.id] || 30;
        var base = Math.atan2(a1.y - ccy, a1.x - ccx);
        var ok = false;
        for (var rr = 18; rr <= 720 && !ok; rr += 12) {
          for (var ai = 0; ai < 17 && !ok; ai++) {
            var side = (ai % 2) ? -1 : 1, mag = Math.ceil(ai / 2);
            var ang = base + side * mag * (Math.PI / 8);
            var lx = a1.x + Math.cos(ang) * rr, ly = a1.y + Math.sin(ang) * rr;
            if (clearAt(lx, ly, w, h)) { a1.lx = lx; a1.ly = ly; ok = true; }
          }
        }
        if (!ok) {
          var best = null, bestD = 1e9;
          for (var gx = 12 + w / 2; gx <= window.innerWidth - 12 - w / 2; gx += 14) {
            for (var gy = 12 + h / 2; gy <= window.innerHeight - 12 - h / 2; gy += 14) {
              if (!clearAt(gx, gy, w, h)) continue;
              var dd = (gx - a1.x) * (gx - a1.x) + (gy - a1.y) * (gy - a1.y);
              if (dd < bestD) { bestD = dd; best = { x: gx, y: gy }; }
            }
          }
          if (best) { a1.lx = best.x; a1.ly = best.y; ok = true; }
        }
        if (!ok) { a1.lx = a1.x; a1.ly = a1.y; }
        placed.push({ lx: a1.lx, ly: a1.ly, w: w, h: h });
        dbg.push(a1.id + (ok ? '' : '!'));
      });
      window.STAGE_LABELS = dbg;
      window.STAGE_OBS = obs;
    } else {
      window.STAGE_LABELS = [];
    }
    // two leaders crossing reads as a tangle, so the later label yields
    (function () {
      var segs = pending.map(function (a) { return { a: a, x1: a.x, y1: a.y, x2: a.lx, y2: a.ly }; });
      var cross = function (q, r) {
        var d1 = (q.x2 - q.x1) * (r.y1 - q.y1) - (q.y2 - q.y1) * (r.x1 - q.x1);
        var d2 = (q.x2 - q.x1) * (r.y2 - q.y1) - (q.y2 - q.y1) * (r.x2 - q.x1);
        var d3 = (r.x2 - r.x1) * (q.y1 - r.y1) - (r.y2 - r.y1) * (q.x1 - r.x1);
        var d4 = (r.x2 - r.x1) * (q.y2 - r.y1) - (r.y2 - r.y1) * (q.x2 - r.x1);
        return ((d1 > 0) !== (d2 > 0)) && ((d3 > 0) !== (d4 > 0));
      };
      for (var i1 = 0; i1 < segs.length; i1++) {
        if (segs[i1].a.hide) continue;
        for (var j1 = i1 + 1; j1 < segs.length; j1++) {
          if (segs[j1].a.hide) continue;
          if (!cross(segs[i1], segs[j1])) continue;
          if (segs[j1].a.id === 'chassis') { segs[i1].a.hide = true; break; }
          segs[j1].a.hide = true;
        }
      }
    })();
    pending.forEach(function (lab) {
      var dx = lab.x - lab.lx, dy = lab.y - lab.ly;
      var reach = Math.sqrt(dx * dx + dy * dy);
      lab.el.style.transform = 'translate(-50%,-50%) translate(' + lab.lx.toFixed(1) + 'px,' + lab.ly.toFixed(1) + 'px)';
      lab.el.style.setProperty('--llen', reach.toFixed(1) + 'px');
      lab.el.style.setProperty('--lang', Math.atan2(dy, dx).toFixed(3) + 'rad');
      var labOn = lab.on && !lab.hide && labelFade > 0.02;
      lab.el.classList.toggle('on', labOn);
      lab.el.style.opacity = labOn ? labelFade.toFixed(3) : '0';
      lab.el.style.transition = labOn ? '' : 'none';
    });

    for (var it = 0; it < 10; it++) {
      var movedAny = false;
      for (var di = 0; di < pendingDots.length; di++) {
        for (var dj = di + 1; dj < pendingDots.length; dj++) {
          var A = pendingDots[di], B = pendingDots[dj];
          var ddx = B.ax - A.ax, ddy = B.ay - A.ay;
          var dist = Math.sqrt(ddx * ddx + ddy * ddy);
          if (dist < 30) {
            movedAny = true;
            if (dist < 0.5) { ddx = 0; ddy = -1; dist = 1; }
            var push = (30 - dist) * 0.5 + 0.5;
            A.ax -= (ddx / dist) * push; A.ay -= (ddy / dist) * push;
            B.ax += (ddx / dist) * push; B.ay += (ddy / dist) * push;
          }
        }
      }
      pendingDots.forEach(function (d) {
        d.ax = Math.max(26, Math.min(window.innerWidth - 26, d.ax));
        d.ay = Math.max(26, Math.min(window.innerHeight - 26, d.ay));
      });
      if (!movedAny) break;
    }
    pendingDots.forEach(function (d) {
      d.el.style.transform = 'translate(-50%,-50%) translate(' + d.ax.toFixed(1) + 'px,' + d.ay.toFixed(1) + 'px)';
      var lx = d.x - d.ax, ly = d.y - d.ay;
      var reach = Math.max(0, Math.sqrt(lx * lx + ly * ly) - 12);
      d.el.style.setProperty('--dllen', reach.toFixed(1) + 'px');
      d.el.style.setProperty('--dlang', Math.atan2(ly, lx).toFixed(3) + 'rad');
    });

    var listOn = narrow && labelFade > 0.02 && explode > 0.25 && comp < 0;
    listEl.classList.toggle('on', listOn);
    listEl.style.opacity = listOn ? labelFade.toFixed(3) : '0';
    if (listCur !== comp) {
      if (listCur >= 0 && listCur < listItems.length) listItems[listCur].classList.remove('cur');
      if (comp >= 0 && comp < listItems.length) listItems[comp].classList.add('cur');
      listCur = comp;
    }


    noteEl.textContent = (assemblyState === 'ready') ? NOTE_PARTIAL : NOTE_PLACEHOLDER;
    noteEl.classList.toggle('on', noteEl.textContent !== '' &&
      ((explode > 0.2 && comp < 0) || comp >= 0));
    arrived = (minE > 0.985);

    renderer.render(scene, camera);
  }

  /* ---------- sizing ---------- */
  function resize() {
    measurePhases();
    buildKF();
    var w = window.innerWidth, h = window.innerHeight;
    var dpr = Math.min(window.devicePixelRatio || 1, w < 900 ? 1.75 : 2);
    renderer.setPixelRatio(dpr);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // a narrow screen would crop the car, so pull the camera back on phones
    viewFit = w / h < 1 ? clamp(1.35 / Math.max(w / h, 0.5), 1, 1.9) : 1;
    measureLabW();
    narrow = w < 640;
    document.body.classList.toggle('narrow', narrow);
    if (!narrow) {
      for (var did in dots) dots[did].classList.remove('on');
      listEl.classList.remove('on');
    }
    // on a phone the stage keeps the top two thirds so text has room
    camera.setViewOffset(w, h, w < 900 ? 0 : -w * 0.22, w < 900 ? h * 0.14 : 0, w, h);
    rig.position.x = 0;
    camera.updateProjectionMatrix();
    draw(progress());
  }

  /* ---------- chapter text ---------- */
  var chapters = [].slice.call(document.querySelectorAll('.ch-in'));
  function fadeChapters() {
    var vh = window.innerHeight;
    var c0 = narrow ? vh * 0.70 : vh * 0.5;
    var span = narrow ? vh * 0.40 : vh * 0.62;
    chapters.forEach(function (el) {
      var r = el.getBoundingClientRect();
      var mid = r.top + r.height / 2;
      var d = Math.abs(mid - c0) / span;
      var a = clamp(1 - d, 0, 1);
      el.style.opacity = a.toFixed(3);
      el.style.transform = 'translateY(' + ((1 - a) * 18).toFixed(1) + 'px)';
    });
  }

  /* ---------- loop ---------- */
  var ticking = false, queued = false;
  function frame() {
    ticking = false;
    draw(progress());
    fadeChapters();
  }
  function onScroll() {
    if (ticking) { queued = true; return; }
    ticking = true;
    requestAnimationFrame(frame);
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', resize);
  window.addEventListener('orientationchange', resize);
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden) draw(progress());
  });

  // a scroll position can be opened directly, for screenshots and links:
  // build.html#p=0.42
  function jumpFromHash() {
    var m = /p=([0-9.]+)/.exec(window.location.hash || '');
    if (!m) return false;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    window.scrollTo(0, clamp(parseFloat(m[1]), 0, 1) * max);
    return true;
  }

  measurePhases();
  buildKF();
  resize();
  fadeChapters();
  draw(progress());
  // screen-space box of every visible part, so a label can be checked against
  // the geometry itself and not only against the other labels
  function partRects() {
    var out = [];
    PARTS.forEach(function (part) {
      var g = groups[part.id];
      if (!g || !g.visible) return;
      g.updateWorldMatrix(true, true);   // this frame's transform, not the last one
      var box = new THREE.Box3().setFromObject(g);
      if (box.isEmpty()) return;
      var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      for (var c = 0; c < 8; c++) {
        var v = new THREE.Vector3(
          (c & 1) ? box.max.x : box.min.x,
          (c & 2) ? box.max.y : box.min.y,
          (c & 4) ? box.max.z : box.min.z
        ).project(camera);
        var sx = (v.x * 0.5 + 0.5) * window.innerWidth;
        var sy = (-v.y * 0.5 + 0.5) * window.innerHeight;
        x0 = Math.min(x0, sx); x1 = Math.max(x1, sx);
        y0 = Math.min(y0, sy); y1 = Math.max(y1, sy);
      }
      out.push({ id: part.id, x0: x0, y0: y0, x1: x1, y1: y1 });
    });
    return out;
  }

  window.STAGE = { draw: draw, progress: progress, jump: jumpFromHash, partRects: partRects,
    phase: function () { return { apart: PH.apart, comp: PH.comp, end: PH.end }; },
    step: function (p) { return componentIndex(p); } };
  jumpFromHash();
  window.addEventListener('hashchange', jumpFromHash);

  // a fixed timeline position can be held for a screenshot: build.html#d=0.36
  var hold = /d=([0-9.]+)/.exec(window.location.hash || '');
  if (hold) {
    var hp = clamp(parseFloat(hold[1]), 0, 1);
    (function spin() {
      draw(hp);
      fadeChapters();
      requestAnimationFrame(spin);
    })();
  }
})();
