(function () {
  // Photos that fail to load get one quiet retry 1.5s later (a host can drop a file for a moment,
  // e.g. while a new version is being published). Catches failures before and after this script runs.
  var retryImg = function (img) {
    var src = img.getAttribute('src');
    if (!src || img.dataset.retried) return;
    img.dataset.retried = '1';
    setTimeout(function () { img.src = src + (src.indexOf('?') < 0 ? '?' : '&') + 'retry=' + Date.now(); }, 1500);
  };
  document.addEventListener('error', function (e) { if (e.target.tagName === 'IMG') retryImg(e.target); }, true);
  Array.prototype.forEach.call(document.images, function (img) { if (img.complete && !img.naturalWidth) retryImg(img); });

  var header = document.querySelector('.blg-header');
  var burger = document.querySelector('.blg-burger');
  var nav = document.getElementById('site-nav');
  var lastY = window.scrollY;
  var ticking = false;

  // Sticky header: hide on scroll down, reveal on scroll up
  function onScroll() {
    var y = window.scrollY;
    header.classList.toggle('is-scrolled', y > 8);
    if (!header.classList.contains('is-open')) {
      if (y > lastY + 6 && y > 120) header.classList.add('is-hidden');
      else if (y < lastY - 6 || y <= 120) header.classList.remove('is-hidden');
    }
    lastY = y;
    ticking = false;
  }
  window.addEventListener('scroll', function () {
    if (!ticking) { requestAnimationFrame(onScroll); ticking = true; }
  }, { passive: true });
  onScroll();

  // Mobile menu
  function setOpen(open) {
    header.classList.toggle('is-open', open);
    burger.setAttribute('aria-expanded', String(open));
    burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  }
  burger.addEventListener('click', function () { setOpen(!header.classList.contains('is-open')); });
  nav.addEventListener('click', function (e) { if (e.target.closest('a')) setOpen(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });

  // Header dropdowns: hover opens them on desktop; the chevron button opens them for touch and keyboard.
  var groups = Array.prototype.slice.call(document.querySelectorAll('.nav-group'));
  function closeGroups(except) {
    groups.forEach(function (g) {
      if (g === except) return;
      g.classList.remove('is-open');
      g.querySelector('.nav-group__toggle').setAttribute('aria-expanded', 'false');
    });
  }
  groups.forEach(function (g) {
    var t = g.querySelector('.nav-group__toggle');
    t.addEventListener('click', function () {
      var open = !g.classList.contains('is-open');
      closeGroups(g);
      g.classList.toggle('is-open', open);
      t.setAttribute('aria-expanded', String(open));
    });
  });
  document.addEventListener('click', function (e) { if (!e.target.closest('.nav-group')) closeGroups(); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeGroups(); });

  // Before & after sliders: the range input sets how much of the "after" photo shows.
  document.querySelectorAll('.ba__range').forEach(function (r) {
    var frame = r.closest('.ba__frame');
    var set = function () { frame.style.setProperty('--pos', r.value + '%'); };
    r.addEventListener('input', set);
    set();
  });

  // Homepage before & after: scrolling through the pinned section wipes "before" into "after".
  // The first and last 12% of the scroll hold still, so each photo is seen whole before and after the pass.
  var reveal = document.querySelector('.reveal');
  if (reveal) {
    var rFrame = reveal.querySelector('.reveal__frame');
    var lAfter = reveal.querySelector('.reveal__label--after'), lBefore = reveal.querySelector('.reveal__label--before');
    var paint = function () {
      var r = reveal.getBoundingClientRect(), travel = r.height - window.innerHeight;
      var p = travel > 0 ? Math.min(1, Math.max(0, -r.top / travel)) : 1;
      var pos = Math.min(1, Math.max(0, (p - 0.12) / 0.76));
      rFrame.style.setProperty('--pos', (pos * 100).toFixed(2) + '%');
      lAfter.style.opacity = pos > 0.12 ? 1 : 0;
      lBefore.style.opacity = pos < 0.88 ? 1 : 0;
    };
    // scroll events already arrive once per frame, and paint() only reads one rect and sets one variable
    window.addEventListener('scroll', paint, { passive: true });
    window.addEventListener('resize', paint);
    paint();
  }

  // Active link for the section in view
  var links = Array.prototype.slice.call(nav.querySelectorAll('a[href^="#"]:not(.blg-btn)'));
  var sections = links.map(function (a) { return document.querySelector(a.getAttribute('href')); }).filter(Boolean);
  if ('IntersectionObserver' in window) {
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          links.forEach(function (a) { a.classList.toggle('is-active', a.getAttribute('href') === '#' + en.target.id); });
        }
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    sections.forEach(function (s) { spy.observe(s); });
  }

  // Respect reduced motion: pause the hero video on the poster
  var video = document.querySelector('.blg-hero__media');
  // upright phones play the 9:16 cut (picked by <source media>), so show its first frame as the poster too
  if (video && window.matchMedia('(orientation: portrait) and (max-width: 767px)').matches) { video.poster = 'assets/hero-mobile-poster.jpg'; }
  if (video && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { video.removeAttribute('autoplay'); video.pause(); }

  // Featured work carousel: endless loop.
  // The projects are rendered three times (copy | originals | copy). Whenever the
  // carousel comes to rest on a copy, it jumps to the identical original slide
  // without animation, so scrolling never reaches an end.
  var track = document.querySelector('.fw-track');
  if (track) {
    var originals = Array.prototype.slice.call(track.querySelectorAll('.fw-slide'));
    var n = originals.length;
    function makeCopy(slide) {
      var c = slide.cloneNode(true);
      c.setAttribute('aria-hidden', 'true');
      c.querySelectorAll('button').forEach(function (b) { b.tabIndex = -1; });
      return c;
    }
    var before = document.createDocumentFragment();
    originals.forEach(function (s) { before.appendChild(makeCopy(s)); });
    track.insertBefore(before, track.firstChild);
    originals.forEach(function (s) { track.appendChild(makeCopy(s)); });
    var slides = Array.prototype.slice.call(track.querySelectorAll('.fw-slide'));
    var current = n;
    var target = null; // slide an arrow click is heading to, so quick clicks add up
    var clickedAt = 0;

    function centerOf(el) { return el.offsetLeft + el.offsetWidth / 2 - track.clientWidth / 2; }
    function setWidth() { return slides[n].offsetLeft - slides[0].offsetLeft; }
    function jumpTo(left) {
      track.classList.add('is-jumping');
      track.style.scrollBehavior = 'auto';
      track.scrollLeft = left;
      track.style.scrollBehavior = '';
      requestAnimationFrame(function () { requestAnimationFrame(function () { track.classList.remove('is-jumping'); }); });
    }
    function markCurrent() {
      var mid = track.scrollLeft + track.clientWidth / 2, best = 0, bestD = Infinity;
      slides.forEach(function (s, i) { var d = Math.abs(s.offsetLeft + s.offsetWidth / 2 - mid); if (d < bestD) { bestD = d; best = i; } });
      current = best;
      slides.forEach(function (s, i) { s.classList.toggle('is-current', i % n === best % n); });
    }
    function recenter() {
      // An arrow glide that a newer click interrupted is still under way: wait for it to land.
      if (target !== null && Date.now() - clickedAt < 1200 && Math.abs(track.scrollLeft - centerOf(slides[target])) > 2) return;
      target = null;
      markCurrent();
      if (current < n) { jumpTo(track.scrollLeft + setWidth()); current += n; }
      else if (current >= 2 * n) { jumpTo(track.scrollLeft - setWidth()); current -= n; }
    }
    function goTo(i) {
      i = Math.max(0, Math.min(slides.length - 1, i));
      target = i;
      clickedAt = Date.now();
      track.scrollTo({ left: centerOf(slides[i]), behavior: 'smooth' });
    }

    var raf, settle;
    track.addEventListener('scroll', function () {
      cancelAnimationFrame(raf); raf = requestAnimationFrame(markCurrent);
      clearTimeout(settle); settle = setTimeout(recenter, 140);
    }, { passive: true });
    if ('onscrollend' in window) track.addEventListener('scrollend', function () { clearTimeout(settle); recenter(); });

    document.querySelectorAll('.fw-arrow').forEach(function (b) {
      b.addEventListener('click', function () { goTo((target === null ? current : target) + Number(b.dataset.dir)); });
    });
    track.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight') { e.preventDefault(); goTo((target === null ? current : target) + 1); }
      if (e.key === 'ArrowLeft') { e.preventDefault(); goTo((target === null ? current : target) - 1); }
    });

    // Start on the first original project, with copies peeking in on both sides
    jumpTo(centerOf(slides[n]));
    markCurrent();
    window.addEventListener('resize', function () { jumpTo(centerOf(slides[n + current % n])); markCurrent(); });

  }

  // Photo popup: any element with data-full opens it (the homepage carousel, the Projects grid).
  var box = document.querySelector('.fw-lightbox');
  if (box) {
    var boxImg = box.querySelector('img'), boxCap = box.querySelector('.fw-cap');
    document.addEventListener('click', function (e) {
      var btn = e.target.closest('[data-full]');
      if (!btn) return;
      var item = btn.closest('.fw-slide, .proj-card');
      var title = item && item.querySelector('.fw-title, .proj-title');
      var meta = item && item.querySelector('.fw-meta, .proj-meta');
      boxImg.src = btn.dataset.full;
      boxImg.alt = (item && item.querySelector('img') || {}).alt || '';
      boxCap.textContent = title ? title.textContent + (meta ? ' — ' + meta.textContent : '') : '';
      box.classList.remove('is-closing');
      box.showModal();
    });
    // Close with a short exit (160ms) instead of vanishing; Esc goes through the same path.
    var closeBox = function () {
      if (!box.open || box.classList.contains('is-closing')) return;
      box.classList.add('is-closing');
      setTimeout(function () { box.classList.remove('is-closing'); box.close(); }, 160);
    };
    box.querySelector('.fw-close').addEventListener('click', closeBox);
    box.addEventListener('click', function (e) { if (e.target === box) closeBox(); });
    box.addEventListener('cancel', function (e) { e.preventDefault(); closeBox(); });
  }

  // Town map: lines draw out from Bensalem to each town once the map scrolls into view.
  var tmap = document.querySelector('.tmap');
  if (tmap && 'IntersectionObserver' in window && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    tmap.classList.add('is-waiting');
    var mapSpy = new IntersectionObserver(function (entries) {
      if (!entries[0].isIntersecting) return;
      void tmap.offsetWidth;
      tmap.classList.remove('is-waiting');
      mapSpy.disconnect();
    }, { threshold: 0.35 });
    mapSpy.observe(tmap);
  }

  // Estimate pop-up: every button marked data-open-estimate opens it; closes with a short exit like the photo popup.
  var estimate = document.getElementById('estimate');
  if (estimate) {
    var openEstimate = function (e) {
      if (e) e.preventDefault();
      // A button that names a service ("Get an estimate for mulch") fills that service in for them.
      var svc = e && e.currentTarget && e.currentTarget.dataset ? e.currentTarget.dataset.service : '';
      var select = document.getElementById('f-service');
      if (svc && select) { select.value = svc; select.dispatchEvent(new Event('change', { bubbles: true })); }
      estimate.classList.remove('is-closing');
      if (!estimate.open) estimate.showModal();
      var formEl = document.getElementById('estimate-form');
      if (!formEl.hidden) formEl.elements.name.focus(); else document.getElementById('estimate-sent').focus();
    };
    var closeEstimate = function () {
      if (!estimate.open || estimate.classList.contains('is-closing')) return;
      estimate.classList.add('is-closing');
      setTimeout(function () { estimate.classList.remove('is-closing'); estimate.close(); }, 160);
    };
    document.querySelectorAll('[data-open-estimate]').forEach(function (b) { b.addEventListener('click', openEstimate); });
    estimate.querySelector('.estimate__close').addEventListener('click', closeEstimate);
    estimate.addEventListener('click', function (e) { if (e.target === estimate) closeEstimate(); });
    estimate.addEventListener('cancel', function (e) { e.preventDefault(); closeEstimate(); });
    if (location.hash === '#estimate') openEstimate();
  }

  // Estimate form: posts JSON to the Morgan Web Co form pipeline (dashboard.morganwebco.com/api/forms),
  // which checks the Turnstile token, logs the lead to Breen's CRM and emails it.
  // FORM_LIVE stays false on the mockup: nothing is sent and the success screen says so.
  // To go live: set it to true, add the site's hostname to the Turnstile widget in Cloudflare,
  // and add the site's row to the D1 sites table.
  var FORM_LIVE = false;
  var FORM_ENDPOINT = 'https://dashboard.morganwebco.com/api/forms';
  if (FORM_LIVE) {
    var check = document.getElementById('estimate-check');
    check.hidden = false;
    check.classList.add('cf-turnstile');
    check.setAttribute('data-theme', 'dark');
    check.setAttribute('data-size', 'flexible');
    var ts = document.createElement('script');
    ts.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js';
    ts.async = true; ts.defer = true;
    document.head.appendChild(ts);
  }
  var form = document.getElementById('estimate-form');
  var sent = document.getElementById('estimate-sent');
  var checks = [
    { input: form.elements.name, error: document.getElementById('e-name'), test: function (v) {
      return v.trim() ? '' : 'Add your name';
    } },
    { input: form.elements.phone, error: document.getElementById('e-phone'), test: function (v) {
      var digits = v.replace(/\D/g, '').length;
      if (!digits) return 'Add a phone number';
      return digits < 10 ? 'Include the area code' : '';
    } }
  ];
  function showError(c, msg) {
    c.error.textContent = msg;
    if (msg) c.input.setAttribute('aria-invalid', 'true'); else c.input.removeAttribute('aria-invalid');
  }
  // Once a field has been flagged, its message clears as soon as the entry is fixed.
  // Keep a draft as people type, so a reload or a return visit opens where they stopped.
  var DRAFT_KEY = 'blg-estimate-draft-v2'; // v2: service options moved to title case
  var draftFields = ['name', 'phone', 'address', 'service', 'message'];
  var serviceSelect = form.elements.service;
  function markService() { serviceSelect.classList.toggle('is-empty', !serviceSelect.value); }
  function saveDraft() {
    var draft = {};
    draftFields.forEach(function (n) { draft[n] = form.elements[n].value; });
    try { localStorage.setItem(DRAFT_KEY, JSON.stringify(draft)); } catch (err) {}
  }
  function clearDraft() { try { localStorage.removeItem(DRAFT_KEY); } catch (err) {} }
  try {
    var saved = JSON.parse(localStorage.getItem(DRAFT_KEY) || 'null');
    if (saved) draftFields.forEach(function (n) { if (saved[n]) form.elements[n].value = saved[n]; });
  } catch (err) {}
  markService();
  form.addEventListener('input', saveDraft);
  form.addEventListener('change', function () { markService(); saveDraft(); });

  checks.forEach(function (c) {
    c.input.addEventListener('input', function () {
      if (c.input.getAttribute('aria-invalid') === 'true' && !c.test(c.input.value)) showError(c, '');
    });
  });

  var formError = document.getElementById('estimate-error');
  var submitBtn = form.querySelector('[type="submit"]');
  var CALL_LINE = 'call or text <a href="tel:+12154357010">(215) 435-7010</a>';
  function showFormError(html) {
    formError.innerHTML = html;
    formError.hidden = !html;
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    showFormError('');
    var firstBad = null;
    checks.forEach(function (c) {
      var msg = c.test(c.input.value);
      showError(c, msg);
      if (msg && !firstBad) firstBad = c.input;
    });
    if (firstBad) { firstBad.focus(); return; }

    var d = new FormData(form);
    var payload = {
      name: (d.get('name') || '').trim(),
      phone: (d.get('phone') || '').trim(),
      address: (d.get('address') || '').trim(),
      service: d.get('service') || 'Not Sure Yet',
      message: (d.get('message') || '').trim(),
      botcheck: d.get('botcheck') || '',
      // Turnstile fills this in on its own; it goes to the server whole.
      'cf-turnstile-response': d.get('cf-turnstile-response') || ''
    };
    if (!FORM_LIVE) { showSent(payload); return; }
    if (!payload['cf-turnstile-response']) {
      showFormError('The security check is still loading. Give it a moment and send again, or ' + CALL_LINE + '.');
      return;
    }

    var label = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = 'Sending…';

    fetch(FORM_ENDPOINT, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify(payload)
    }).then(function (res) {
      return res.json().catch(function () { return {}; });
    }).then(function (json) {
      if (!json || !json.ok) throw new Error('not sent');
      showSent(payload);
    }).catch(function () {
      submitBtn.disabled = false;
      submitBtn.textContent = label;
      if (window.turnstile) { try { window.turnstile.reset(); } catch (err) {} }
      showFormError('Your request didn’t go through. Try again, or ' + CALL_LINE + ' and Breen’s will take it over the phone.');
    });
  });

  // The panel they filled in becomes the confirmation, shown from its top.
  function showSent(p) {
    var summary = sent.querySelector('.sent__summary');
    summary.textContent = '';
    [['Name', p.name], ['Phone', p.phone], ['Address', p.address], ['Service', form.elements.service.value]]
      .forEach(function (row) {
        if (!row[1]) return;
        var dt = document.createElement('dt'); dt.textContent = row[0];
        var dd = document.createElement('dd'); dd.textContent = row[1];
        summary.appendChild(dt); summary.appendChild(dd);
      });
    document.getElementById('estimate-preview').hidden = FORM_LIVE;
    form.hidden = true;
    sent.hidden = false;
    if (estimate) estimate.scrollTop = 0;
    sent.classList.remove('is-in'); void sent.offsetWidth; sent.classList.add('is-in');
    sent.focus({ preventScroll: true });
    clearDraft();
    form.reset();
    markService();
    submitBtn.disabled = false;
    submitBtn.textContent = 'Send Request';
    if (window.turnstile) { try { window.turnstile.reset(); } catch (err) {} }
  }

  // Done closes the pop-up; opening it again starts a fresh request.
  document.getElementById('estimate-done').addEventListener('click', function () {
    if (estimate && estimate.open) estimate.querySelector('.estimate__close').click();
    setTimeout(function () {
      sent.hidden = true;
      sent.classList.remove('is-in');
      form.hidden = false;
    }, 200);
  });

  document.getElementById('year').textContent = new Date().getFullYear();
})();
