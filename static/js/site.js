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

// Only one video plays at a time: when a Vimeo player starts, pause the others.
window.addEventListener('load', function () {
  if (!window.Vimeo) return;
  var frames = Array.prototype.slice.call(document.querySelectorAll('iframe[src*="player.vimeo.com"]'))
    .filter(function (f) { return f.src.indexOf('background=1') === -1; });
  if (frames.length < 2) return;
  var players = frames.map(function (f) { return new Vimeo.Player(f); });
  players.forEach(function (p) {
    p.on('play', function () {
      players.forEach(function (other) { if (other !== p) other.pause().catch(function () {}); });
    });
  });
});
