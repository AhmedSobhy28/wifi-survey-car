/*
 * Hardware build section: the photo stage follows the step you are reading.
 *
 * Enhancement only. Without this file the section still lists every step with
 * its photo inline (see the media query in build.css); with it, the desktop
 * layout swaps the photo as you scroll. Nothing is set as an inline style
 * attribute, because the page's CSP only allows the site's own stylesheet.
 */
(function () {
  'use strict';

  var B = window.BUILD;
  var root = document.getElementById('hw-root');
  if (!B || !B.steps || !root) return;

  var frame = document.getElementById('hw-frame');
  var slotsBox = document.getElementById('hw-slots');
  var spotsBox = document.getElementById('hw-spots');
  var stepsBox = document.getElementById('hw-steps');
  var curEl = document.getElementById('hw-cur');
  var totalEl = document.getElementById('hw-total');
  var fillEl = document.getElementById('hw-fill');
  var badgeEl = document.getElementById('hw-badge');
  var calibEl = document.getElementById('hw-calib');

  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var calibrate = /[?&]calibrate/.test(window.location.search);
  var total = B.steps.length;
  var shown = -1;
  var slots = [];
  var steps = [];

  function pad(n) { return (n < 10 ? '0' : '') + n; }

  frame.style.setProperty('--hw-ar', (B.aspect || '4 / 3').replace(/\s+/g, ' '));

  if (B.placeholder === false) {
    if (badgeEl && badgeEl.parentNode) badgeEl.parentNode.removeChild(badgeEl);
    root.classList.add('hw-ready');
  }
  if (calibrate) root.classList.add('hw-calibrate');
  if (totalEl) totalEl.textContent = pad(total);

  function spotElement(spot, delayMs) {
    var el = document.createElement('span');
    el.className = 'hw-spot' + (spot.x > 66 ? ' hw-l' : '');
    el.style.left = spot.x + '%';
    el.style.top = spot.y + '%';
    if (delayMs) el.style.transitionDelay = delayMs + 'ms';

    var dot = document.createElement('i');
    var label = document.createElement('b');
    label.textContent = spot.label;
    el.appendChild(dot);
    el.appendChild(label);
    return el;
  }

  B.steps.forEach(function (step, index) {
    var slot = document.createElement('div');
    slot.className = 'hw-slot';
    var img = document.createElement('img');
    img.src = step.file;
    img.alt = step.title + ', step ' + step.id;
    img.loading = index === 0 ? 'eager' : 'lazy';
    img.decoding = 'async';
    img.style.objectPosition = step.focal || '50% 50%';
    slot.appendChild(img);
    slotsBox.appendChild(slot);
    slots.push(slot);

    var article = document.createElement('article');
    article.className = 'hw-step';

    var figure = document.createElement('figure');
    figure.className = 'hw-inline';
    var figureImg = document.createElement('img');
    figureImg.src = step.file;
    figureImg.alt = step.title;
    figureImg.loading = 'lazy';
    figureImg.style.objectPosition = step.focal || '50% 50%';
    var caption = document.createElement('figcaption');
    caption.className = 'hw-ispots';
    (step.spots || []).forEach(function (spot) {
      var el = spotElement(spot, 0);
      el.classList.add('is-on');
      caption.appendChild(el);
    });
    figure.appendChild(figureImg);
    figure.appendChild(caption);
    article.appendChild(figure);

    var n = document.createElement('p');
    n.className = 'hw-n';
    var rule = document.createElement('em');
    n.appendChild(rule);
    n.appendChild(document.createTextNode('Step ' + step.id));
    article.appendChild(n);

    var title = document.createElement('h3');
    title.textContent = step.title;
    article.appendChild(title);

    var body = document.createElement('p');
    body.textContent = step.body;
    article.appendChild(body);

    var look = document.createElement('p');
    look.className = 'hw-look';
    var dot = document.createElement('s');
    var lookText = document.createElement('span');
    lookText.textContent = step.look;
    look.appendChild(dot);
    look.appendChild(lookText);
    article.appendChild(look);

    var file = document.createElement('p');
    file.className = 'hw-file';
    file.textContent = step.file + ' · ' + (B.aspect || '4 / 3') + ' · focal ' + (step.focal || '50% 50%');
    article.appendChild(file);

    stepsBox.appendChild(article);
    steps.push(article);
  });

  function setStep(index) {
    if (index === shown) return;
    shown = index;

    slots.forEach(function (el, k) { el.classList.toggle('is-on', k === index); });
    steps.forEach(function (el, k) {
      el.classList.toggle('is-on', k === index);
      if (k === index) el.setAttribute('aria-current', 'step');
      else el.removeAttribute('aria-current');
    });

    if (curEl) curEl.textContent = B.steps[index].id;
    if (fillEl) fillEl.style.width = ((index + 1) / total) * 100 + '%';

    spotsBox.textContent = '';
    (B.steps[index].spots || []).forEach(function (spot, k) {
      var el = spotElement(spot, reduce.matches ? 0 : 90 + k * 70);
      spotsBox.appendChild(el);
      window.requestAnimationFrame(function () { el.classList.add('is-on'); });
    });
  }

  var scheduled = false;

  function pickStep() {
    scheduled = false;
    var middle = window.innerHeight * 0.5;
    var best = 0;
    var bestDistance = Infinity;

    for (var k = 0; k < steps.length; k++) {
      var box = steps[k].getBoundingClientRect();
      var distance = Math.abs(box.top + box.height / 2 - middle);
      if (distance < bestDistance) { bestDistance = distance; best = k; }
    }
    setStep(best);
  }

  window.addEventListener('scroll', function () {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(pickStep);
  }, { passive: true });
  window.addEventListener('resize', function () {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(pickStep);
  });

  steps.forEach(function (el) {
    el.addEventListener('click', function () {
      el.scrollIntoView({ behavior: reduce.matches ? 'auto' : 'smooth', block: 'center' });
    });
  });

  if (calibrate) {
    frame.addEventListener('click', function (event) {
      var box = frame.getBoundingClientRect();
      var x = ((event.clientX - box.left) / box.width * 100).toFixed(1);
      var y = ((event.clientY - box.top) / box.height * 100).toFixed(1);
      calibEl.textContent = 'x: ' + x + ', y: ' + y + '  (step ' + B.steps[shown].id + ')';
    });
  }

  setStep(0);
  pickStep();
})();
