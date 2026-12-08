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
    { id: 'wires',    name: 'Jumper wires',    size: [40, 10, 30],   pos: [20, 70, 26],   color: 0x6b6b6b }
  ];

  var NOTE_PLACEHOLDER = 'Labelled boxes are placeholders for parts still being modelled';
  var NOTE_PARTIAL = 'One part is still a labelled box: the jumper wires';
  var ASSEMBLY_URL = '3d/glb/assembly-parts.glb';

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
    el.innerHTML = '<b>' + p.name + '</b>' + (p.real ? '' : '<span class="ph">placeholder</span>');
    el.style.fontSize = '15px';
    labelHost.appendChild(el);
    labels[p.id] = el;
  });

  /* a phone cannot hold thirteen floating labels around the car at 390 px, so
     below 640 px the parts carry a numbered dot and one numbered line per
     part sits under the stage: nothing can overflow or collide there */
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
    d.textContent = String(i + 1);
    labelHost.appendChild(d);
    dots[p.id] = d;
    var li = document.createElement('li');
    li.innerHTML = '<b>' + (i + 1) + '</b><span>' + p.name + '</span>';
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
          });
          if (box.isEmpty()) { missing.push(part.id); return; }
          var centre = box.getCenter(new THREE.Vector3());
          var size = box.getSize(new THREE.Vector3());
          // the part now sits where the model puts it, at its modelled size
          part.pos = [centre.x * 1000, centre.y * 1000, centre.z * 1000];
          part.size = [size.x * 1000, size.y * 1000, size.z * 1000];
          part.display = 38 / Math.max(part.size[0], part.size[1], part.size[2]);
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
    var a = PH.apart[0], b = PH.apart[1], c = PH.board[0], d = PH.board[1];
    var e = PH.comp[0], f = PH.comp[1], g = PH.end[0];
    var at = function (p, k) {
      return { p: p, cam: k.cam.slice(), tgt: k.tgt.slice(), yaw: k.yaw };
    };
    KF = [
      at(0, CAM.rest),
      at(Math.min(a * 0.5, 0.05), CAM.settle),
      at(a + (b - a) * 0.6, CAM.wide),
      at(b + (c - b) * 0.25, CAM.deck),
      at(c + (d - c) * 0.45, CAM.board),
      at(d + (e - d) * 0.5, CAM.part),
      at(e + (f - e) * 0.9, CAM.part),
      at(Math.min(f + (g - f) * 0.35, g), CAM.end),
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

  var PH = { apart: [0.07, 0.24], board: [0.24, 0.46], comp: [0.46, 0.86], end: [0.90, 1.0] };

  function measurePhases() {
    var secs = [].slice.call(document.querySelectorAll('main#film .ch'));
    if (secs.length < 6) return;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    if (max <= 0) return;
    var at = function (i) { return clamp(secs[i].offsetTop / max, 0, 1); };
    PH.apart = [at(1) - 0.02, at(2)];
    PH.board = [at(2), at(3)];
    PH.comp = [at(3), at(4)];
    PH.end = [at(5), 1];
  }

  PARTS.forEach(function (p) {
    var longest = Math.max(p.size[0], p.size[1], p.size[2]);
    p.display = 38 / longest;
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
  var UP = new THREE.Vector3(0, 1, 0);
  var viewFit = 1;   // a tall phone screen needs the camera further back
  var narrow = false;  // under 640 px: numbered dots and a list, not labels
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
    for (var pass = 0; pass < 3; pass++) {
      camera.position.copy(tgt).addScaledVector(dir, distance);
      camera.lookAt(tgt);
      camera.updateMatrixWorld(true);
      camera.matrixWorldInverse.copy(camera.matrixWorld).invert();

      var minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9;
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

  function draw(p) {
    var k = sampleKF(p);

    // how far the parts are scattered, and how much of the car is left
    var explode = smooth(PH.apart[0], PH.apart[0] + (PH.apart[1] - PH.apart[0]) * 0.75, p);
    var carFade = 1 - smooth(PH.board[0], PH.board[0] + 0.05, p);
    var backTogether = smooth(PH.comp[1] - 0.02, PH.comp[1] + 0.05, p);
    var comp = componentIndex(p);

    // the come-together beat is about the assembly, not the naming: the labels
    // and the list fade out as the parts start to converge
    var labelFade = 1 - smooth(PH.comp[1] - 0.07, PH.comp[1] - 0.015, p);

    // the board's own turn: inside the safe range, -12 to +12
    var boardTurn = smooth(PH.board[0] + 0.06, PH.board[1] - 0.02, p) * 24 - 12;

    var anyPart = false;
    var pending = [];
    var pendingDots = [];
    sceneBox.makeEmpty();

    PARTS.forEach(function (part, i) {
      var g = groups[part.id];
      var isHero = !!part.hero;
      var isModel = !!part.model;
      var base = new THREE.Vector3(part.pos[0], part.pos[1], part.pos[2]);
      var dir = new THREE.Vector3(part.pos[0], part.pos[1] * 0.35 + 10, part.pos[2]).normalize();
      // the chassis is the base plate: it stays put while the rest lifts off it
      var spread = (part.id === 'chassis') ? 0 : 215;

      if (backTogether > 0) explode = mix(explode, 0, backTogether);

      var vis = carFade;
      var scale = 1;
      var rotY = 0, rotX = 0;

      g.position.copy(base).addScaledVector(dir, explode * spread);

      if (comp >= 0) {
        vis = (i === comp) ? 1 : 0;
        if (i === comp) {
          g.position.set(0, 0, 0);
          scale = part.display * (isHero ? 1.9 : 1);
          rotY = isHero ? 0.32 : 0.5;
        }
      }

      if (backTogether > 0) vis = mix(vis, 1, backTogether);

      if (isHero) {
        // the board is the one part that comes forward on its own and turns
        // up for the board's own beat, then home again as the car reassembles
        var rise = smooth(PH.board[0] - 0.04, PH.board[0] + 0.03, p)
                 * (1 - smooth(PH.comp[1] - 0.02, PH.comp[1] + 0.06, p));
        if (comp < 0) {
          g.position.set(mix(base.x, 0, rise), mix(base.y, 0, rise), mix(base.z, 0, rise));
          rotY = THREE.MathUtils.degToRad(boardTurn);
          rotX = mix(0, 0.30, smooth(PH.board[0], PH.board[0] + 0.06, p)) * rise;
          scale = mix(1, 1.9, rise);
          vis = (smooth(0.25, 0.30, p) > 0.02 || carFade > 0.02) ? 1 : 0;
        } else if (i === comp) {
          vis = 1;
        } else {
          vis = 0;
        }
      }

      // a part with no model yet is shown only during its own beat, so it
      // cannot float inside a car that is otherwise real
      if (!isModel && assemblyState === 'ready' && comp !== i) vis = 0;

      g.rotation.set(rotX, rotY, 0);
      g.visible = vis > 0.02;
      g.scale.setScalar(scale * (0.6 + 0.4 * vis));
      if (g.visible) { anyPart = true; sceneBox.expandByObject(g); }

      // labels: only while the parts are spread out, or on the part in focus
      var el = labels[part.id];
      var dot = dots[part.id];
      var showLabel = g.visible && (explode > 0.25 || i === comp) && labelFade > 0.02;
      if (showLabel) {
        g.getWorldPosition(tmpV);
        tmpV.project(camera);
        var x = (tmpV.x * 0.5 + 0.5) * window.innerWidth;
        var y = (-tmpV.y * 0.5 + 0.5) * window.innerHeight;
        var onScreen = tmpV.z < 1 && x > 20 && x < window.innerWidth - 20 && y > 20 && y < window.innerHeight - 20;
        if (narrow) {
          // the dot sits just clear of its part on a short leader, so it never
          // covers a small part; the set is separated below so two numbers a
          // few pixels apart cannot stack
          var ddx0 = x - window.innerWidth * 0.5, ddy0 = y - window.innerHeight * 0.30;
          var dl0 = Math.sqrt(ddx0 * ddx0 + ddy0 * ddy0) || 1;
          dot.style.opacity = labelFade.toFixed(3);
          dot.classList.toggle('on', onScreen);
          pendingDots.push({ el: dot, x: x, y: y,
                             ax: x + (ddx0 / dl0) * 22, ay: y + (ddy0 / dl0) * 22 });
        } else {
          // the label sits clear of its part, and the whole set is placed once
          // every part has been measured so neighbours can be staggered
          var cx = window.innerWidth * 0.72, cy = window.innerHeight * 0.46;
          var vx = x - cx, vy = y - cy;
          var len = Math.sqrt(vx * vx + vy * vy) || 1;
          var out = 46;
          pending.push({ el: el, id: part.id, x: x, y: y, w: labW[part.id] || 130,
                         lx: x + (vx / len) * out, ly: y + (vy / len) * out, on: onScreen });
        }
      } else {
        el.classList.remove('on');
        el.style.opacity = '0';   // a part that is not on screen keeps no ghost label
        dot.classList.remove('on');
        dot.style.opacity = '0';
      }
    });

    // stagger the labels so two parts a few millimetres apart do not read as
    // one grey block of text: same column pushes the lower one down
    pending.sort(function (a, b) { return a.ly - b.ly; });
    for (var li = 0; li < pending.length; li++) {
      var a1 = pending[li], moved = true, guard = 0;
      while (moved && guard++ < 40) {
        moved = false;
        for (var lj = 0; lj < li; lj++) {
          var b1 = pending[lj];
          var needW = (a1.w + b1.w) * 0.5 + 10;
          var needH = ((labH[a1.id] || 30) + (labH[b1.id] || 30)) * 0.5 + 6;
          if (Math.abs(a1.lx - b1.lx) < needW && Math.abs(a1.ly - b1.ly) < needH) {
            a1.ly = b1.ly + needH + 2;
            moved = true;
          }
        }
      }
    }
    pending.forEach(function (lab) {
      var dx = lab.x - lab.lx, dy = lab.y - lab.ly;
      var reach = Math.sqrt(dx * dx + dy * dy);
      lab.el.style.transform = 'translate(-50%,-50%) translate(' + lab.lx.toFixed(1) + 'px,' + lab.ly.toFixed(1) + 'px)';
      lab.el.style.setProperty('--llen', reach.toFixed(1) + 'px');
      lab.el.style.setProperty('--lang', Math.atan2(dy, dx).toFixed(3) + 'rad');
      var labOn = lab.on && labelFade > 0.02;
      lab.el.classList.toggle('on', labOn);
      lab.el.style.opacity = labOn ? labelFade.toFixed(3) : '0';
    });

    for (var it = 0; it < 10; it++) {
      var movedAny = false;
      for (var di = 0; di < pendingDots.length; di++) {
        for (var dj = di + 1; dj < pendingDots.length; dj++) {
          var A = pendingDots[di], B = pendingDots[dj];
          var ddx = B.ax - A.ax, ddy = B.ay - A.ay;
          var dist = Math.sqrt(ddx * ddx + ddy * ddy);
          if (dist < 26) {
            movedAny = true;
            if (dist < 0.5) { ddx = 0; ddy = -1; dist = 1; }
            var push = (26 - dist) * 0.5 + 0.5;
            A.ax -= (ddx / dist) * push; A.ay -= (ddy / dist) * push;
            B.ax += (ddx / dist) * push; B.ay += (ddy / dist) * push;
          }
        }
      }
      if (!movedAny) break;
    }
    pendingDots.forEach(function (d) {
      d.el.style.transform = 'translate(-50%,-50%) translate(' + d.ax.toFixed(1) + 'px,' + d.ay.toFixed(1) + 'px)';
      var lx = d.x - d.ax, ly = d.y - d.ay;
      var reach = Math.max(0, Math.sqrt(lx * lx + ly * ly) - 12);
      d.el.style.setProperty('--dllen', reach.toFixed(1) + 'px');
      d.el.style.setProperty('--dlang', Math.atan2(ly, lx).toFixed(3) + 'rad');
    });

    var listOn = narrow && labelFade > 0.02 && (explode > 0.25 || comp >= 0);
    listEl.classList.toggle('on', listOn);
    listEl.style.opacity = listOn ? labelFade.toFixed(3) : '0';
    if (listCur !== comp) {
      if (listCur >= 0 && listCur < listItems.length) listItems[listCur].classList.remove('cur');
      if (comp >= 0 && comp < listItems.length) listItems[comp].classList.add('cur');
      listCur = comp;
    }

    // yaw swings the camera around the car, so it is never seen dead-on flat
    var tgtV = new THREE.Vector3(k.tgt[0], k.tgt[1], k.tgt[2]);
    var offV = new THREE.Vector3(k.cam[0] - k.tgt[0], k.cam[1] - k.tgt[1], k.cam[2] - k.tgt[2]);
    offV.applyAxisAngle(UP, THREE.MathUtils.degToRad(k.yaw));
    offV.normalize();

    // then pull back far enough that everything on screen sits inside the
    // stage's own box: the car never crops, and never runs into the copy
    var spreadAmt = clamp(Math.max(explode, comp >= 0 ? 1 : 0) * (1 - backTogether), 0, 1);
    var fit = fitBox(anyPart ? sceneBox : null, offV, spreadAmt);
    camera.position.copy(fit.centre).addScaledVector(offV, fit.distance);
    camera.lookAt(fit.centre);

    noteEl.textContent = (assemblyState === 'ready') ? NOTE_PARTIAL : NOTE_PLACEHOLDER;
    noteEl.classList.toggle('on', (explode > 0.2 && comp < 0) || comp >= 0);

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
    chapters.forEach(function (el) {
      var r = el.getBoundingClientRect();
      var mid = r.top + r.height / 2;
      var d = Math.abs(mid - vh * 0.5) / (vh * 0.62);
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
  window.STAGE = { draw: draw, progress: progress, jump: jumpFromHash };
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
