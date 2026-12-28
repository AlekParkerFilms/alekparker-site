(function () {
  var btn = document.querySelector('.menu-btn');
  if (!btn) return;
  var header = document.querySelector('.site-header');
  btn.addEventListener('click', function () {
    var open = header.classList.toggle('menu-open');
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  });
  header.querySelectorAll('.nav a').forEach(function (a) {
    a.addEventListener('click', function () {
      header.classList.remove('menu-open');
      btn.setAttribute('aria-expanded', 'false');
      btn.setAttribute('aria-label', 'Open menu');
    });
  });
})();

// Lost Tapes episodes: clicking an episode loads it into the main player at the top of the page.
(function () {
  var player = document.getElementById('main-player');
  var eps = document.querySelectorAll('.ep[data-yt]');
  if (!player || !eps.length) return;
  eps.forEach(function (a) {
    a.addEventListener('click', function (ev) {
      var id = a.getAttribute('data-yt');
      if (!id) return;
      ev.preventDefault();
      player.innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0" title="' +
        a.querySelector('.tile__t').textContent.replace(/"/g, '&quot;') + '" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>';
      eps.forEach(function (o) { o.classList.toggle('is-playing', o === a); });
      player.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
  });
})();

// Hero reel sound toggle: the reel starts muted; this turns sound on or off for the visible copy.
window.addEventListener('load', function () {
  var btn = document.querySelector('.hero__sound');
  if (!btn || !window.Vimeo) return;
  var frames = Array.prototype.slice.call(document.querySelectorAll('.hero__media iframe'));
  var players = frames.map(function (f) { return new Vimeo.Player(f); });
  btn.addEventListener('click', function () {
    var on = btn.getAttribute('aria-pressed') !== 'true';
    frames.forEach(function (f, i) {
      if (f.offsetParent === null) return; // hidden copy (desktop vs phone)
      var p = players[i];
      p.setMuted(!on).catch(function () {});
      if (on) { p.setVolume(1).catch(function () {}); p.play().catch(function () {}); }
    });
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    btn.setAttribute('aria-label', on ? 'Turn sound off' : 'Turn sound on');
  });
});

// Vimeo players (not the homepage reel):
// - only one plays at a time;
// - when a video ends, the player goes back to how it looked when the page loaded
//   (your custom thumbnail with its play button, or Vimeo's own cover image).
var VIMEO_SANDBOX = 'allow-scripts allow-same-origin allow-presentation allow-popups allow-popups-to-escape-sandbox allow-forms';
function isVimeo(f) { return f && f.src && f.src.indexOf('player.vimeo.com') > -1; }
function pauseOthers(except) {
  if (!window.Vimeo) return;
  document.querySelectorAll('iframe[src*="player.vimeo.com"]').forEach(function (v) {
    if (v !== except && !v.closest('.hero__media')) new Vimeo.Player(v).pause().catch(function () {});
  });
}
function restore(frame) {
  if (frame._facade) { frame.replaceWith(frame._facade); return; }
  // A plain player: swap in a fresh copy so it shows its cover image again.
  var fresh = frame.cloneNode(false);
  fresh.removeAttribute('data-wired');
  frame.replaceWith(fresh);
  wire(fresh);
}
function wire(frame) {
  if (!window.Vimeo || !isVimeo(frame) || frame.closest('.hero__media') || frame.dataset.wired) return;
  frame.dataset.wired = '1';
  var p = new Vimeo.Player(frame);
  p.on('play', function () { pauseOthers(frame); });
  var done = false;
  var finish = function () { if (!done) { done = true; restore(frame); } };
  p.on('ended', finish);
  // Some videos never send "ended" (Vimeo's end-screen setting): also catch the last moment of playback.
  p.on('timeupdate', function (d) { if (d && d.duration && d.seconds >= d.duration - 0.35) finish(); });
  p.on('pause', function (d) { if (d && d.duration && d.seconds >= d.duration - 0.6) finish(); });
}
window.addEventListener('load', function () {
  document.querySelectorAll('iframe[src*="player.vimeo.com"]').forEach(wire);
});

// Videos with a custom thumbnail: show the thumbnail, load the player only when clicked.
document.querySelectorAll('.yt-facade').forEach(function (btn) {
  btn.addEventListener('click', function () {
    var id = btn.getAttribute('data-yt');
    var f = document.createElement('iframe');
    f.src = btn.getAttribute('data-src') || ('https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0');
    f.title = btn.getAttribute('aria-label').replace(/^Play /, '');
    f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    f.allowFullscreen = true;
    if (isVimeo(f)) { f.setAttribute('sandbox', VIMEO_SANDBOX); f._facade = btn; }
    btn.replaceWith(f);
    pauseOthers(f);
    wire(f);
  });
});

// Contact form (Formspree): send without leaving the page, then show the thank-you page.
document.querySelectorAll('form[data-ajax-form]').forEach(function (form) {
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var btn = form.querySelector('button[type="submit"], .btn');
    if (btn) { btn.disabled = true; btn.dataset.label = btn.textContent; btn.textContent = 'Sending…'; }
    fetch(form.action, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } })
      .then(function (r) { if (!r.ok) throw new Error('send failed'); window.location.href = '/thanks/'; })
      .catch(function () {
        if (btn) { btn.disabled = false; btn.textContent = btn.dataset.label; }
        var note = form.querySelector('.form__error') || form.appendChild(Object.assign(document.createElement('p'), { className: 'form__error' }));
        note.textContent = 'Something went wrong sending your message. Please email alekparkerfilms@gmail.com instead.';
      });
  });
});

// Menu bar stays at the top; show a thin line under it once the page has scrolled.
(function () {
  var h = document.querySelector('.site-header');
  if (!h) return;
  var set = function () { h.classList.toggle('is-scrolled', window.scrollY > 4); };
  window.addEventListener('scroll', set, { passive: true });
  document.addEventListener('fullscreenchange', set);
  document.addEventListener('webkitfullscreenchange', set);
  set();
})();
