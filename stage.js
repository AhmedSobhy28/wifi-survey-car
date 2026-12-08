/* ============================================================
   The Wi-Fi survey car, as one pinned 3D stage.

   One canvas is fixed behind the page. Scroll position drives a
   single timeline: the car is assembled, comes apart, leaves the
   motor driver alone, the driver turns inside its safe yaw, each
   part takes its turn, then the car comes back together.

   Everything is real 3D. The motor driver is the modelled board
   with the photograph baked onto it (assets/l298n-board.glb).
   The other eight parts are PLACEHOLDERS: labelled boxes at the
   real dimensions, replaced one at a time by dropping a GLB in
   assets/ and naming it in PARTS below.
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
    { id: 'chassis',   name: 'Chassis',        size: [150, 5, 112], pos: [0, -4, 0],      color: 0x24272b },
    { id: 'motors',    name: 'Gear motors',    size: [64, 34, 34],  pos: [-74, 4, 0],     color: 0x3a3f45, mirror: true },
    { id: 'power',     name: '2 x 18650',      size: [70, 22, 44],  pos: [-4, 16, 6],     color: 0x8a6a2f },
    { id: 'esp32',     name: 'ESP32 board',    size: [51, 4, 26],   pos: [18, 32, -34],   color: 0x1d3b2a },
    { id: 'driver',    name: 'L298N driver',   size: [43, 26, 43],  pos: [-30, 34, -30],  color: 0x8e2433, real: 'assets/l298n-board.glb' },
    { id: 'sonar',     name: 'HC-SR04',        size: [45, 18, 20],  pos: [30, 22, 44],    color: 0x1f3f6b },
    { id: 'imu',       name: 'IMU breakout',   size: [22, 4, 16],   pos: [18, 40, -34],   color: 0x2b2f6b },
    { id: 'wires',     name: 'Jumper wires',   size: [40, 10, 30],  pos: [56, 30, 8],     color: 0x6b6b6b }
  ];

  var NOTE_PLACEHOLDER = 'Labelled boxes are placeholders for parts still being modelled';

  /* ---------- renderer, scene, camera ---------- */
  var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setClearColor(0x0b0b0c, 1);
  renderer.outputEncoding = THREE.sRGBEncoding;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.08;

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

  var key = new THREE.DirectionalLight(0xfff3e2, 1.6);
  key.position.set(-180, 320, 220);
  scene.add(key);
  var fill = new THREE.DirectionalLight(0xcfe0ff, 0.45);
  fill.position.set(240, 120, -160);
  scene.add(fill);
  var rim = new THREE.DirectionalLight(0xffffff, 0.6);
  rim.position.set(0, 90, -320);
  scene.add(rim);
  scene.add(new THREE.HemisphereLight(0x3a424c, 0x0a0b0c, 0.75));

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
    if (p.mirror) {
      var m2 = mesh.clone();
      m2.position.x = p.size[0] * 1.18;
      mesh.position.x = -p.size[0] * 0.09;
      g.add(m2);
    }
    g.position.set(p.pos[0], p.pos[1], p.pos[2]);
    rig.add(g);
    groups[p.id] = g;

    var el = document.createElement('div');
    el.className = 'lab';
    el.innerHTML = '<b>' + p.name + '</b>' + (p.real ? '' : '<span class="ph">placeholder</span>');
    labelHost.appendChild(el);
    labels[p.id] = el;
  });

  /* the real board */
  (function loadBoard() {
    var loader = new THREE.GLTFLoader();
    if (THREE.DRACOLoader) {
      var draco = new THREE.DRACOLoader();
      draco.setDecoderPath('vendor/draco/');
      loader.setDRACOLoader(draco);
    }
    var url = 'assets/l298n-board.glb';
    loader.load(url, function (gltf) {
      var root = gltf.scene;
      // the baked photo plate: build the material here and load the map as a
      // plain image, so no loader extension or CSP path can drop it
      var flatTex = null;
      root.traverse(function (o) {
        if (!o.isMesh || !o.material || o.material.name !== 'photomask') return;
        var m = new THREE.MeshStandardMaterial({ roughness: 0.45, metalness: 0, side: THREE.DoubleSide });
        o.material = m;
        if (flatTex) { m.map = flatTex; m.needsUpdate = true; return; }
        new THREE.TextureLoader().load('assets/board_top.jpg?v=1', function (t) {
          t.encoding = THREE.sRGBEncoding;
          t.flipY = false;
          t.anisotropy = 4;
          flatTex = t; m.map = t; m.needsUpdate = true;
          document.body.dataset.pmap = 'tex:' + t.image.width;
          draw(progress());
        });
      });
      var box = new THREE.Box3().setFromObject(root);
      var size = box.getSize(new THREE.Vector3());
      var centre = box.getCenter(new THREE.Vector3());
      var s = 43 / Math.max(size.x, size.z);
      root.scale.setScalar(s);
      root.updateMatrixWorld(true);
      var b2 = new THREE.Box3().setFromObject(root);
      root.position.sub(b2.getCenter(new THREE.Vector3()));   // centre at its own origin
      var holder = new THREE.Group();
      holder.add(root);
      // the board lies flat in its own frame; stand it up so the face is
      // towards the camera once the parts are gone
      holder.rotation.x = 0;
      var p = PARTS.filter(function (x) { return x.real; })[0];
      holder.position.set(p.pos[0], p.pos[1], p.pos[2]);
      groups[p.id].add(holder);
      groups[p.id].userData.real = holder;
      document.body.dataset.board = 'loaded';
      document.body.dataset.bsize = [size.x.toFixed(2), size.y.toFixed(2), size.z.toFixed(2)].join('x');
      ready = true;
      draw(progress());
    }, undefined, function (err) {
      console.error('board load failed:', err && (err.message || err));
      // no asset: the labelled box stays, and it says so
      groups.driver.children[0].visible = true;
      document.body.dataset.board = 'failed';
      ready = true;
    });
  })();

  /* ---------- timeline ---------- */
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };
  function smooth(a, b, x) {
    var t = clamp((x - a) / (b - a), 0, 1);
    return t * t * (3 - 2 * t);
  }
  function mix(a, b, t) { return a + (b - a) * t; }

  var KF = [
    { p: 0.00, cam: [0, 250, 560], tgt: [0, 6, 0], yaw: -14 },
    { p: 0.08, cam: [0, 235, 520], tgt: [0, 6, 0], yaw: -8 },
    { p: 0.22, cam: [0, 380, 900], tgt: [0, 6, 0], yaw: 0 },
    { p: 0.30, cam: [0, 190, 430], tgt: [0, 6, 0], yaw: 0 },
    { p: 0.42, cam: [0, 120, 300], tgt: [0, 0, 0], yaw: 0 },
    { p: 0.56, cam: [0, 74, 250], tgt: [0, 0, 0], yaw: 0 },
    { p: 0.86, cam: [0, 86, 270], tgt: [0, 0, 0], yaw: 0 },
    { p: 0.93, cam: [0, 280, 640], tgt: [0, 6, 0], yaw: 6 },
    { p: 1.00, cam: [0, 310, 700], tgt: [0, 6, 0], yaw: 0 }
  ];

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

  function draw(p) {
    var k = sampleKF(p);

    // how far the parts are scattered, and how much of the car is left
    var explode = smooth(PH.apart[0], PH.apart[0] + (PH.apart[1] - PH.apart[0]) * 0.75, p);
    var carFade = 1 - smooth(PH.board[0], PH.board[0] + 0.05, p);
    var backTogether = smooth(PH.comp[1] - 0.02, PH.comp[1] + 0.05, p);
    var comp = componentIndex(p);

    // the board's own turn: inside the safe range, -12 to +12
    var boardTurn = smooth(PH.board[0] + 0.06, PH.board[1] - 0.02, p) * 24 - 12;

    var anyPart = false;

    PARTS.forEach(function (part, i) {
      var g = groups[part.id];
      var dir = new THREE.Vector3(part.pos[0], part.pos[1] * 0.4 + 12, part.pos[2]).normalize();

      if (backTogether > 0) {
        explode = mix(explode, 0, backTogether);
      }

      var base = new THREE.Vector3(part.pos[0], part.pos[1], part.pos[2]);
      g.position.copy(base).addScaledVector(dir, explode * 110);

      var vis = carFade;
      var scale = 1;

      if (comp >= 0) {
        vis = (i === comp) ? 1 : 0;
        if (i === comp) {
          // the part comes forward, alone, in front of the camera
          g.position.set(0, 0, 0);
          scale = part.display;
        }
      }

      if (backTogether > 0) vis = mix(vis, 1, backTogether);

      if (part.real) {
        // the real board: it is what stays when the rest has gone
        var real = g.userData.real;
        var holdScale = comp >= 0 ? (i === comp ? part.display * 1.9 : 0) : mix(1, 1.9, smooth(0.26, 0.33, p));
        if (real) real.scale.setScalar(holdScale || 0.0001);
        if (i === comp || comp < 0) {
          g.position.set(mix(base.x, 0, smooth(0.26, 0.33, p)), mix(base.y, 0, smooth(0.26, 0.33, p)), mix(base.z, 0, smooth(0.26, 0.33, p)));
          g.rotation.y = THREE.MathUtils.degToRad(boardTurn);
          g.rotation.x = mix(0, 0.30, smooth(0.30, 0.36, p)) * (comp < 0 ? 1 : 0);
        }
        g.visible = comp < 0 ? smooth(0.25, 0.30, p) > 0.02 || carFade > 0.02 : i === comp;
        if (comp >= 0 && i === comp) { g.position.set(0, 0, 0); g.rotation.set(0, 0.32, 0); }
      } else {
        g.visible = vis > 0.02;
        g.scale.setScalar(scale * (0.6 + 0.4 * vis));
        if (comp >= 0 && i === comp) { g.rotation.y = 0.5; }
        else { g.rotation.set(0, 0, 0); }
        if (g.visible) anyPart = true;
      }

      // labels: only while the parts are spread out, or on the part in focus
      var el = labels[part.id];
      var showLabel = g.visible && (explode > 0.25 || i === comp);
      if (showLabel) {
        g.getWorldPosition(tmpV);
        tmpV.project(camera);
        var x = (tmpV.x * 0.5 + 0.5) * window.innerWidth;
        var y = (-tmpV.y * 0.5 + 0.5) * window.innerHeight;
        var onScreen = tmpV.z < 1 && x > 20 && x < window.innerWidth - 20 && y > 20 && y < window.innerHeight - 20;
        el.style.transform = 'translate(-50%,-50%) translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)';
        el.classList.toggle('on', onScreen);
      } else {
        el.classList.remove('on');
      }
    });

    camera.position.set(k.cam[0], k.cam[1], k.cam[2]);
    camera.lookAt(k.tgt[0], k.tgt[1], k.tgt[2]);

    noteEl.textContent = NOTE_PLACEHOLDER;
    noteEl.classList.toggle('on', (explode > 0.2 && comp < 0) || comp >= 0);

    renderer.render(scene, camera);
  }

  /* ---------- sizing ---------- */
  function resize() {
    measurePhases();
    var w = window.innerWidth, h = window.innerHeight;
    var dpr = Math.min(window.devicePixelRatio || 1, w < 900 ? 1.75 : 2);
    renderer.setPixelRatio(dpr);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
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
