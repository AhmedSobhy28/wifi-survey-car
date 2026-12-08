/* Pinned stage, chapters passing over it.
   One photograph holds the frame; the chapter you are on decides
   which one, how it is scaled and where the light falls.
   Everything is driven by scroll position, so the change is
   continuous rather than a slide change. */
(function () {
  'use strict';
  var data = window.BUILD;
  if (!data || !data.steps || !data.steps.length) return;

  var steps = data.steps;
  var shots = document.getElementById('shots');
  var chapters = document.getElementById('chapters');
  var stage = document.getElementById('stage');
  var cur = document.getElementById('cur');
  var fill = document.getElementById('fill');
  if (!shots || !chapters || !stage) return;

  var pad = function (n) { return n < 10 ? '0' + n : '' + n; };

  steps.forEach(function (s, i) {
    var img = new Image();
    img.className = 'shot';
    img.src = s.file;
    img.alt = s.alt || '';
    img.decoding = 'async';
    if (i === 0) { img.fetchPriority = 'high'; } else { img.loading = 'lazy'; }
    shots.appendChild(img);

    var ch = document.createElement('article');
    ch.className = 'ch';
    ch.innerHTML =
      '<div class="ch-in">' +
        '<p class="ch-k">Step ' + pad(i + 1) + '<span> / ' + pad(steps.length) + '</span></p>' +
        '<h3 class="ch-t">' + s.title + '</h3>' +
        '<p class="ch-l">' + s.line + '</p>' +
        '<ul class="ch-list">' + s.list.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ul>' +
      '</div>';
    chapters.appendChild(ch);
  });

  var shotEls = Array.prototype.slice.call(shots.children);
  var chEls = Array.prototype.slice.call(chapters.children);
  var ins = chEls.map(function (el) { return el.firstChild; });
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var vh = window.innerHeight;
  var mx = 0.5, my = 0.42, px = 0, py = 0;
  var ticking = false;
  var active = -1;

  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }

  function frame() {
    ticking = false;
    vh = window.innerHeight;
    var mid = vh / 2;

    var best = 9, bestI = -1;
    for (var i = 0; i < chEls.length; i++) {
      var r = chEls[i].getBoundingClientRect();
      var q = clamp((mid - (r.top + r.height / 2)) / vh, -1.1, 1.1);
      var a = clamp((0.52 - Math.abs(q)) / 0.04, 0, 1);
      var shot = shotEls[i];

      if (reduce) {
        shot.style.opacity = a > 0.5 ? 1 : 0;
        shot.style.transform = 'none';
        ins[i].style.opacity = a > 0.5 ? 1 : 0;
        ins[i].style.transform = 'none';
      } else {
        shot.style.opacity = a.toFixed(3);
        if (a > 0.001) {
          var sc = 1.0 + 0.06 * (0.5 - clamp(q, -0.5, 0.5));
          var ty = clamp(q, -0.5, 0.5) * 2.4;
          shot.style.transform =
            'translate3d(' + px.toFixed(2) + 'px,' + (py + ty).toFixed(2) + 'px,0) scale(' + sc.toFixed(4) + ')';
        }
        var ta = clamp(1 - Math.abs(q) * 2.4, 0, 1);
        ins[i].style.opacity = ta.toFixed(3);
        ins[i].style.transform = 'translate3d(0,' + (clamp(q, -0.6, 0.6) * 34).toFixed(1) + 'px,0)';
      }

      if (Math.abs(q) < best) { best = Math.abs(q); bestI = i; }
    }
    if (bestI >= 0) active = bestI;

    if (active >= 0) {
      if (cur) cur.textContent = pad(active + 1);
      if (fill) fill.style.transform = 'scaleX(' + ((active + 1) / steps.length).toFixed(4) + ')';
    }
  }

  function request() {
    if (!ticking) { ticking = true; window.requestAnimationFrame(frame); }
  }

  window.addEventListener('scroll', request, { passive: true });
  window.addEventListener('resize', request);

  if (!reduce) {
    stage.addEventListener('pointermove', function (e) {
      var r = stage.getBoundingClientRect();
      mx = clamp((e.clientX - r.left) / r.width, 0, 1);
      my = clamp((e.clientY - r.top) / r.height, 0, 1);
      px = (mx - 0.5) * 14;
      py = (my - 0.5) * 9;
      stage.style.setProperty('--mx', (mx * 100).toFixed(1) + '%');
      stage.style.setProperty('--my', (my * 100).toFixed(1) + '%');
      request();
    }, { passive: true });
    stage.addEventListener('pointerleave', function () {
      px = 0; py = 0; mx = 0.5; my = 0.42;
      stage.style.setProperty('--mx', '50%');
      stage.style.setProperty('--my', '42%');
      request();
    }, { passive: true });
  }

  frame();
})();
