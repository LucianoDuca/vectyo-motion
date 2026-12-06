/*!
 * Vectyo Motion — animation core. MIT License.
 *
 * A tiny, seek-only tween engine. Videos are rendered frame by frame, so instead of playing in real time
 * the timeline answers one question: "what does every property look like at second t?".
 * For each element and property, the last tween that has started wins: before it ends it interpolates,
 * after it ends it holds its final value, and before anything has started the first tween's "from" applies.
 * That makes every frame a pure function of t: seeking back and forth always draws the same picture.
 *
 *   var tl = new VMA.Timeline({ ease: 'power3.out' });
 *   tl.fromTo(el, { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: .7, stagger: .1 }, 1.2);
 *   tl.set(el, { opacity: 0 }, 5);
 *   tl.seek(3.4);
 */
(function (root) {
  'use strict';

  // ---------- easing ----------
  function powerIn(n) { return function (p) { return Math.pow(p, n); }; }
  var IN = {
    none: function (p) { return p; },
    linear: function (p) { return p; },
    power0: function (p) { return p; },
    power1: powerIn(2), power2: powerIn(3), power3: powerIn(4), power4: powerIn(5),
    quad: powerIn(2), cubic: powerIn(3), quart: powerIn(4), quint: powerIn(5),
    sine: function (p) { return 1 - Math.cos(p * Math.PI / 2); },
    expo: function (p) { return p === 0 ? 0 : Math.pow(2, 10 * (p - 1)); },
    circ: function (p) { return 1 - Math.sqrt(1 - p * p); },
  };
  function back(s) { s = s == null ? 1.70158 : s; return function (p) { return p * p * ((s + 1) * p - s); }; }
  function elasticOut(a, period) {
    a = Math.max(1, a == null ? 1 : a); period = period || .3;
    var s = period / (2 * Math.PI) * Math.asin(1 / a);
    return function (p) { return p === 0 || p === 1 ? p : a * Math.pow(2, -10 * p) * Math.sin((p - s) * (2 * Math.PI) / period) + 1; };
  }
  var cache = {};
  function ease(name) {
    if (typeof name === 'function') return name;
    name = String(name || 'power3.out');
    if (cache[name]) return cache[name];
    var m = /^(\w+)(?:\.(in|out|inOut))?(?:\(([^)]*)\))?$/.exec(name.replace(/\s/g, ''));
    var kind = m ? m[1] : 'power3', dir = m && m[2] || 'out', args = m && m[3] ? m[3].split(',').map(Number) : [];
    var fin;
    if (kind === 'back') fin = back(args[0]);
    else if (kind === 'elastic') {
      var o = elasticOut(args[0], args[1]);
      fin = function (p) { return 1 - o(1 - p); };
    } else fin = IN[kind] || IN.power3;
    var f = dir === 'in' ? fin : dir === 'out' ? function (p) { return 1 - fin(1 - p); } :
      function (p) { return p < .5 ? fin(p * 2) / 2 : 1 - fin((1 - p) * 2) / 2; };
    if (kind === 'none' || kind === 'linear') f = IN.none;
    return (cache[name] = f);
  }

  // ---------- values ----------
  var TRANSFORM = { x: 'px', y: 'px', z: 'px', xPercent: '%', yPercent: '%', scale: '', scaleX: '', scaleY: '', rotate: 'deg', rotation: 'deg', rotationZ: 'deg', rotationX: 'deg', rotationY: 'deg', skewX: 'deg', skewY: 'deg' };
  var NUM = /-?\d*\.?\d+(?:e[-+]?\d+)?/gi;
  function lerp(a, b, p) {
    if (typeof a === 'number' && typeof b === 'number') return a + (b - a) * p;
    a = String(a); b = String(b);
    var na = a.match(NUM), nb = b.match(NUM);
    if (!na || !nb || na.length !== nb.length) return p < 1 ? a : b;
    var i = 0;
    return b.replace(NUM, function () { var v = +na[i] + (+nb[i] - +na[i]) * p; i++; return +v.toFixed(4); });
  }
  function toArray(t) {
    if (t == null) return [];
    if (typeof t === 'string') return Array.prototype.slice.call(document.querySelectorAll(t));
    if (t.length != null && !t.nodeType && typeof t !== 'function' && !(t instanceof Window)) return Array.prototype.slice.call(t);
    return [t];
  }
  var SKIP = { duration: 1, ease: 1, stagger: 1, delay: 1, repeat: 1, yoyo: 1, onUpdate: 1, immediateRender: 1, overwrite: 1 };

  // ---------- timeline ----------
  function Timeline(defaults) {
    this.defaults = defaults || {};
    this.tracks = [];      // [{ target, props: { name: [segments] } }]
    this.index = new Map();
    this.updates = [];     // [{ target, fn }]
    this.duration = 0;
    this.order = 0;
  }
  Timeline.prototype._track = function (target) {
    var tr = this.index.get(target);
    if (!tr) { tr = { target: target, props: {}, isEl: !!(target && target.style) }; this.index.set(target, tr); this.tracks.push(tr); }
    return tr;
  };
  Timeline.prototype._add = function (targets, from, to, at) {
    var els = toArray(targets), self = this;
    var dur = to.duration != null ? to.duration : (this.defaults.duration != null ? this.defaults.duration : .5);
    var ez = ease(to.ease || this.defaults.ease), stagger = to.stagger || 0;
    var repeat = to.repeat || 0, yoyo = !!to.yoyo;
    at = (at || 0) + (to.delay || 0);
    els.forEach(function (el, i) {
      var start = at + i * stagger, tr = self._track(el);
      Object.keys(to).forEach(function (k) {
        if (SKIP[k]) return;
        var seg = { start: start, dur: dur, from: from && k in from ? from[k] : to[k], to: to[k], ease: ez, repeat: repeat, yoyo: yoyo, n: self.order++ };
        (tr.props[k] = tr.props[k] || []).push(seg);
      });
      if (to.onUpdate) self.updates.push({ target: el, fn: to.onUpdate });
      self.duration = Math.max(self.duration, start + dur * (repeat + 1));
    });
    return this;
  };
  Timeline.prototype.fromTo = function (targets, from, to, at) { return this._add(targets, from, to, at); };
  Timeline.prototype.set = function (targets, vals, at) { return this._add(targets, null, Object.assign({}, vals, { duration: 0 }), at); };
  // "to" needs a known starting point in a seekable timeline: pass it in vars.from, or it starts from the end value
  Timeline.prototype.to = function (targets, vars, at) { return this._add(targets, vars.from || null, vars, at); };

  function valueAt(segs, t) {
    var cur = null;
    for (var i = 0; i < segs.length; i++) {
      var s = segs[i];
      if (s.start <= t + 1e-9 && (!cur || s.start > cur.start || (s.start === cur.start && s.n > cur.n))) cur = s;
    }
    if (!cur) {
      var first = segs[0];
      for (var j = 1; j < segs.length; j++) if (segs[j].start < first.start) first = segs[j];
      return first.from;
    }
    if (cur.dur <= 0) return cur.to;
    var local = t - cur.start, total = cur.dur * (cur.repeat + 1), p;
    if (local >= total) p = cur.yoyo && cur.repeat % 2 === 1 ? 0 : 1;
    else {
      var cycle = Math.floor(local / cur.dur), frac = (local - cycle * cur.dur) / cur.dur;
      p = cur.yoyo && cycle % 2 === 1 ? 1 - frac : frac;
    }
    return lerp(cur.from, cur.to, cur.ease(Math.max(0, Math.min(1, p))));
  }

  function transformOf(v) {
    var tx = v.xPercent || 0, ty = v.yPercent || 0, s = v.scale != null ? v.scale : 1;
    var out = '';
    if (tx || ty) out += 'translate(' + tx + '%, ' + ty + '%) ';
    out += 'translate3d(' + (v.x || 0) + 'px, ' + (v.y || 0) + 'px, ' + (v.z || 0) + 'px)';
    if (v.rotationX) out += ' rotateX(' + v.rotationX + 'deg)';
    if (v.rotationY) out += ' rotateY(' + v.rotationY + 'deg)';
    var rz = (v.rotate || 0) + (v.rotation || 0) + (v.rotationZ || 0);
    if (rz) out += ' rotate(' + rz + 'deg)';
    if (v.skewX || v.skewY) out += ' skew(' + (v.skewX || 0) + 'deg, ' + (v.skewY || 0) + 'deg)';
    var sx = s * (v.scaleX != null ? v.scaleX : 1), sy = s * (v.scaleY != null ? v.scaleY : 1);
    if (sx !== 1 || sy !== 1) out += ' scale(' + sx + ', ' + sy + ')';
    return out;
  }

  Timeline.prototype.seek = function (t) {
    for (var i = 0; i < this.tracks.length; i++) {
      var tr = this.tracks[i], el = tr.target, tf = null;
      for (var k in tr.props) {
        var v = valueAt(tr.props[k], t);
        if (tr.isEl) {
          if (k in TRANSFORM) { (tf = tf || {})[k] = typeof v === 'number' ? v : parseFloat(v); }
          else el.style[k] = typeof v === 'number' && k !== 'opacity' && k !== 'zIndex' ? v + 'px' : v;
        } else el[k] = v;
      }
      if (tf) el.style.transform = transformOf(tf);
    }
    for (var u = 0; u < this.updates.length; u++) this.updates[u].fn.call(this.updates[u].target);
    return this;
  };
  Timeline.prototype.pause = function () { return this; };

  root.VMA = { Timeline: Timeline, ease: ease, lerp: lerp };
})(window);

/*!
 * Vectyo Motion — JSON in, motion graphics out.
 * https://github.com/LucianoDuca/vectyo-motion · MIT License
 *
 * Reads a script (the JSON in <script id="vm-script">) and turns it into a seekable timeline (see anim.js).
 *
 * Contract with the exporter:
 *   window.VM = { width, height, fps, duration, cues, scenes }   cues = sound effects [{ t, type, vol }]
 *   window.vmSeek(t)                                              draws second t (deterministic)
 *   window.vmReady = true                                         once fonts and images are loaded
 *
 * Scene types: title · kinetic · punch · marquee · showcase · intro · list · steps · stats · screens · code · quote · chat ·
 *              compare · logo · outro
 * Every scene can also set: bg (colour field) · transition (how it comes in) · camera (how the shot moves) · beats
 */
(function () {
  'use strict';
  var S = JSON.parse(document.getElementById('vm-script').textContent);
  var FORMATS = { vertical: [1080, 1920], portrait: [1080, 1350], square: [1080, 1080], landscape: [1920, 1080] };
  var WH = FORMATS[S.format || 'vertical'] || FORMATS.vertical;
  var W = WH[0], H = WH[1], FPS = S.fps || 30;
  var LOW = H < 1500, WIDE = W > H;
  var exporting = /[?&]export=1/.test(location.search);
  var embedded = /[?&]embed=1/.test(location.search) || window.__vmEmbed;
  var passive = !!window.__vmPassive;   // a video playing inside another video: the parent drives the clock
  // "bpm": every scene lasts a whole number of beats, so cuts land on the music
  var BPM = +S.bpm || 0, BEAT = BPM ? 60 / BPM : 0;
  function snap(d) { return BEAT ? Math.max(2, Math.round(d / BEAT)) * BEAT : d; }
  var root = document.documentElement;
  if (exporting) root.classList.add('vm-export');
  if (embedded) root.classList.add('vm-embed');

  // ---------- theme ----------
  var DEFAULT = {
    background: '#111014', text: '#FFFFFF', primary: '#3D7BFF', accent: '#BFD4FF', onPrimary: '#FFFFFF',
    beam1: null, beam2: null, muted: '#9C99A6', screen: '#1A1920',
    fontDisplay: 'Inter', fontBody: 'Inter', fontMono: 'JetBrains Mono', displayWeight: 700,
    emphasis: 'normal', backdrop: 'beams', grain: true, wordmarkSpacing: '.08em',
  };
  var T = Object.assign({}, DEFAULT, S.theme || {});
  var THEME = T;
  T.beam1 = T.beam1 || T.primary; T.beam2 = T.beam2 || T.accent;
  var B = Object.assign({}, T.brand || {}, S.brand || {});
  if (S.brand && S.brand.name && !S.brand.logo) { B.logo = null; }
  var vars = {
    '--bg': T.background, '--text': T.text, '--primary': T.primary, '--accent': T.accent, '--on-primary': T.onPrimary,
    '--beam1': T.beam1, '--beam2': T.beam2, '--muted': T.muted, '--screen': T.screen,
    '--f-display': "'" + T.fontDisplay + "', system-ui, sans-serif", '--f-body': "'" + T.fontBody + "', system-ui, sans-serif",
    '--f-mono': "'" + T.fontMono + "', ui-monospace, monospace", '--w-display': T.displayWeight,
    '--surface': T.surface || 'color-mix(in srgb, ' + T.background + ' 80%, #000)', '--em': T.emphasis, '--glow': T.glow != null ? T.glow : 1, '--wordmark-spacing': T.wordmarkSpacing, '--W': W + 'px', '--H': H + 'px',
    '--pill': T.primary, '--on-pill': T.onPrimary, '--secondary': T.secondary || T.beam1,
  };
  Object.keys(vars).forEach(function (k) { root.style.setProperty(k, vars[k]); });
  if (LOW) root.classList.add('vm-low');
  if (WIDE) root.classList.add('vm-wide');
  root.classList.add('vm-fmt-' + (S.format || 'vertical'));
  if (S.look) root.classList.add('vm-look-' + S.look);

  // ---------- helpers ----------
  function el(tag, cls, html) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  // *word* = accent colour · ==word== = highlighter pill · ~~word~~ = outlined · \n = new line (each line animates on its own)
  var ICONS = S._icons || {};
  function em(t) {
    // icons go in last: their data (base64) may contain "==" and must not be read as a highlighter
    return esc(t).replace(/==(.+?)==/g, '<mark class="vm-pill">$1</mark>').replace(/~~(.+?)~~/g, '<span class="vm-ol">$1</span>')
      .replace(/\*(.+?)\*/g, '<em>$1</em>').replace(/\[\[icon:([\w-]+:[\w-]+)\]\]/g, function (_, k) {
        return ICONS[k] ? '<span class="vm-icon" style="-webkit-mask-image:url(&quot;' + ICONS[k] + '&quot;);mask-image:url(&quot;' + ICONS[k] + '&quot;)"></span>' : '';
      });
  }
  function lines(t) {
    return String(t || '').split('\n').map(function (r) { return '<span class="vm-line"><span class="vm-li">' + em(r) + '</span></span>'; }).join('');
  }

  // ---------- colour fields ----------
  function rgb(h) {
    h = String(h || '#000').replace('#', ''); if (h.length === 3) h = h.replace(/./g, '$&$&');
    return [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16) / 255; });
  }
  function lum(h) { var c = rgb(h).map(function (v) { return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; }
  function contrast(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); }
  function pick(bg, xs, min) { for (var i = 0; i < xs.length; i++) if (xs[i] && contrast(bg, xs[i]) >= min) return xs[i]; return lum(bg) > .4 ? '#111111' : '#FFFFFF'; }
  // a scene (or a single word) can sit on a solid colour: text, accents and pills are picked so they stay readable
  function applyBg(node, bg) {
    if (!bg || bg === 'none') return;
    var c = { base: T.background, primary: T.primary, secondary: T.secondary || T.beam1, accent: T.accent, white: '#FFFFFF', black: '#0B0A0D', ink: T.text }[bg] || bg;
    if (!/^#[0-9a-f]{3,8}$/i.test(c)) return;
    var light = lum(c) > .4;
    var text = pick(c, light ? [T.background, T.text, '#111111'] : [T.text, '#FFFFFF'], 7);
    var accent = pick(c, [T.accent, T.primary, T.onPrimary, text].filter(function (x) { return x && x.toLowerCase() !== c.toLowerCase(); }), 3);
    var pill = pick(c, [T.primary, T.accent, text].filter(function (x) { return x && x.toLowerCase() !== c.toLowerCase(); }), 1.8);
    node.classList.add('vm-has-bg', light ? 'vm-on-light' : 'vm-on-dark');
    var st = { '--bg': c, '--text': text, '--accent': accent, '--pill': pill, '--on-pill': pick(pill, [T.onPrimary, '#FFFFFF', T.background], 4.5),
      '--muted': 'color-mix(in srgb, ' + text + ' 62%, ' + c + ')', '--surface': 'color-mix(in srgb, ' + c + ' 86%, ' + (light ? '#000' : '#fff') + ')' };
    Object.keys(st).forEach(function (k) { node.style.setProperty(k, st[k]); });
  }
  function list(xs) { return (xs || []).map(function (x) { return Array.isArray(x) ? x : [x]; }); }
  var LOGO = B.logo || {};
  function brandMark(kind, cls) {
    var src = LOGO[kind] || LOGO.horizontal || LOGO.vertical;
    if (src) return '<img class="' + (cls || 'vm-logo') + '" src="' + src + '" alt="' + esc(B.name || '') + '">';
    return '<div class="vm-wordmark ' + (cls || '') + '"><div class="w">' + esc(B.name || 'Your brand') + '</div>' +
      (B.tagline ? '<div class="s"><i></i>' + esc(B.tagline) + '<i></i></div>' : '') + '</div>';
  }
  function device(p) {
    var body = p.image ? '<img class="vm-shot" src="' + p.image + '" alt="">' : (p.html || '');
    if (p.frame === 'laptop') {
      return '<div class="vm-laptop"><div class="bar"><i></i><i></i><i></i><span>' + esc(p.url || '') + '</span></div><div class="pan">' + body + '</div></div>';
    }
    return '<div class="vm-phone"><div class="pan"><div class="island"></div>' + (p.image ? '' : '<div class="ui-top"></div>') + body + '</div></div>';
  }

  // tiny syntax highlighter for the code scene
  var KW = /^(const|let|var|function|return|import|from|export|default|def|class|if|else|elif|for|while|in|of|async|await|new|true|false|null|None|True|False|try|catch|except|with|as|pip|npm|npx)$/;
  function highlight(code) {
    var re = /(\/\/[^\n]*|#[^\n]*)|("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|`[^`]*`)|(\d+(?:\.\d+)?)|([A-Za-z_$][\w$]*)|(\s+)|([^\sA-Za-z_$\d"'`]+|[\s\S])/g;
    var out = [], m;
    while ((m = re.exec(code))) {
      var cls = m[1] ? 'c' : m[2] ? 's' : m[3] ? 'n' : m[4] ? (KW.test(m[4]) ? 'k' : (/^\s*[:(]/.test(code.slice(re.lastIndex)) ? 'f' : 'i')) : m[5] ? 'w' : 'p';
      out.push([cls, m[0]]);
    }
    return out;
  }

  // ---------- stage ----------
  var frame = el('div'); frame.id = 'vm-frame';
  var stage = el('div'); stage.id = 'vm-stage';
  var back = el('div'); back.id = 'vm-backdrop'; back.className = 'vm-bd-' + T.backdrop;
  // the big faded brand mark behind everything: the logo mark if there is one, or the first letter if the theme asks for it
  var bigMark = LOGO.mark ? '<img class="vm-mark-bg" src="' + LOGO.mark + '" alt="">' : (T.bigLetter ? esc(String(B.name || 'V').charAt(0)) : '');
  back.innerHTML = '<div id="vm-halo"></div><div class="vm-beam" id="vm-beam1"></div><div class="vm-beam" id="vm-beam2"></div>' +
    '<div class="vm-blob" id="vm-blob1"></div><div class="vm-blob" id="vm-blob2"></div><div class="vm-blob" id="vm-blob3"></div>' +
    '<div id="vm-grid"><i></i></div><div id="vm-letter">' + bigMark + '</div>';
  var layers = el('div'); layers.id = 'vm-layers';
  var fx = el('div'); fx.id = 'vm-fx';             // wipes and flashes, above the scenes
  var vignette = el('div'); vignette.id = 'vm-vignette';
  var grain = el('div'); grain.id = 'vm-grain';
  if (T.grain === false) grain.style.display = 'none';
  if (T.vignette === false) vignette.style.display = 'none';
  var bar = S.progress ? el('div') : null;
  if (bar) { bar.id = 'vm-progress'; bar.innerHTML = '<i></i>'; }
  stage.appendChild(back); stage.appendChild(layers); stage.appendChild(fx); stage.appendChild(vignette); stage.appendChild(grain); if (bar) stage.appendChild(bar);
  frame.appendChild(stage);
  document.body.appendChild(frame);

  var tl = new VMA.Timeline({ ease: 'power3.out' });
  var cues = [], embeds = [];
  function punchWords(e) { return e.words || String(e.text || '').split(/\s+/).filter(Boolean); }
  function punchStep(e) { return e.pace || (BEAT ? BEAT * (e.wordBeats || 1) : .42); }
  function cue(t, type, vol) { cues.push({ t: Math.max(0, +t.toFixed(3)), type: type, vol: vol || .5 }); }
  function enter(sel, t, from, extra) {
    if (!sel) return;
    tl.fromTo(sel, Object.assign({ opacity: 0, y: 40 }, from || {}), Object.assign({ opacity: 1, y: 0, x: 0, scale: 1, rotate: 0, filter: 'blur(0px)', duration: .7 }, extra || {}), t);
  }
  // each line slides up from behind its own mask, then the highlighter pills sweep in
  function revealLines(node, t, stagger) {
    var ls = node.querySelectorAll('.vm-li');
    stagger = stagger || .12;
    tl.fromTo(ls, { yPercent: 125, rotate: 5 }, { yPercent: 0, rotate: 0, duration: .9, ease: 'expo.out', stagger: stagger }, t);
    node.querySelectorAll('.vm-pill').forEach(function (p, i) {
      tl.fromTo(p, { backgroundSize: '0% 100%' }, { backgroundSize: '100% 100%', duration: .5, ease: 'power3.inOut' }, t + .35 + ls.length * stagger * .6 + i * .15);
    });
    return ls.length;
  }
  function flash(t, color, peak) {
    var f = el('div', 'vm-flash'); f.style.background = color || '#FFFFFF'; fx.appendChild(f);
    tl.fromTo(f, { opacity: peak || .55 }, { opacity: 0, duration: .32, ease: 'power2.out', immediateRender: false }, t);
    tl.set(f, { opacity: 0 }, 0);
  }
  function countUp(node, value, t) {
    var m = /^([^\d]*)(\d[\d,.]*)(.*)$/.exec(String(value));
    if (!m) { node.innerHTML = em(value); return; }
    var raw = m[2], n = parseFloat(raw.replace(/,/g, '')), dec = (raw.split('.')[1] || '').length, sep = raw.indexOf(',') > -1;
    var obj = { v: 0 };
    function fmt(v) { var s = v.toFixed(dec); if (sep) s = s.replace(/\B(?=(\d{3})+(?!\d))/g, ','); return m[1] + s + m[3]; }
    node.textContent = fmt(0);
    tl.fromTo(obj, { v: 0 }, { v: n, duration: 1.3, ease: 'power2.out', onUpdate: function () { node.textContent = fmt(obj.v); } }, t);
  }
  function head(e, size) {
    return '<div class="vm-head">' + (e.label ? '<div class="vm-label">' + em(e.label) + '</div>' : '') +
      (e.title ? '<h2 class="vm-title vm-fit size-' + (size || 'm') + '">' + lines(e.title) + '</h2>' : '') + '</div>';
  }
  function animHead(n, e, t0) {
    if (e.label) enter(n.querySelector('.vm-label'), t0 + .1, { y: 0, letterSpacing: '.6em' }, { letterSpacing: '.3em' });
    if (e.title) revealLines(n.querySelector('.vm-title'), t0 + .2);
  }

  // ---------- scene types ----------
  // Each type builds its node, says how long it lasts (unless "dur" is set) and animates from second t0.
  var TYPES = {
    title: {
      dur: function (e) { return 2.4 + String(e.text || '').split('\n').length * .5 + (e.subtitle ? 1 : 0); },
      build: function (e) {
        return (e.label ? '<div class="vm-label">' + em(e.label) + '</div>' : '') +
          '<h1 class="vm-title ' + (e.fill ? 'vm-fill' : 'vm-fit') + ' size-' + (e.size || 'xl') + '">' + lines(e.text) + '</h1>' +
          (e.subtitle ? '<p class="vm-sub">' + em(e.subtitle) + '</p>' : '');
      },
      animate: function (n, e, t0) {
        if (e.label) enter(n.querySelector('.vm-label'), t0 + .1, { y: 0, letterSpacing: '.6em' }, { letterSpacing: '.3em' });
        var k = revealLines(n.querySelector('.vm-title'), t0 + .25);
        if (e.subtitle) enter(n.querySelector('.vm-sub'), t0 + .5 + k * .28);
      },
    },
    kinetic: {
      dur: function (e) { return 1 + String(e.text || '').split(/\s+/).length * (e.pace || .32) + 1.4; },
      build: function (e) {
        return '<div class="vm-kinetic">' + String(e.text || '').split(/\s+/).filter(Boolean).map(function (w) {
          var hot = /^\*.*\*[.,!?]*$/.test(w);
          return '<span class="vm-word' + (hot ? ' hot' : '') + '">' + esc(w.replace(/\*/g, '')) + '</span>';
        }).join(' ') + '</div>';
      },
      animate: function (n, e, t0) {
        var pace = e.pace || .32;
        n.querySelectorAll('.vm-word').forEach(function (w, i) {
          var t = t0 + .3 + i * pace, hot = w.classList.contains('hot');
          tl.fromTo(w, { opacity: 0, scale: hot ? 2.4 : 1.6, y: 0, filter: 'blur(12px)' }, { opacity: 1, scale: 1, filter: 'blur(0px)', duration: hot ? .55 : .4, ease: hot ? 'back.out(2.4)' : 'power3.out' }, t);
          if (hot) { tl.fromTo(layers, { x: -10 }, { x: 0, duration: .35, ease: 'elastic.out(1,.3)' }, t + .05); cue(t, 'pop', .6); }
        });
      },
    },
    // one word at a time, filling the whole screen, each on its own beat (and its own colour, if you want)
    punch: {
      dur: function (e) { return punchWords(e).length * punchStep(e) + .3; },
      build: function (e) {
        return '<div class="vm-punch">' + punchWords(e).map(function (w) {
          var hot = /^\*.*\*[.,!?…]*$/.test(w);
          return '<div class="vm-pw"><span class="vm-pwt vm-fitw' + (hot ? ' hot' : '') + '">' + em(w.replace(/^\*(.*)\*([.,!?…]*)$/, '$1$2')) + '</span></div>';
        }).join('') + '</div>';
      },
      animate: function (n, e, t0) {
        var st = punchStep(e), bgs = e.bgs || [], ws = n.querySelectorAll('.vm-pw');
        ws.forEach(function (w, i) {
          var t = t0 + i * st;
          if (bgs.length) applyBg(w, bgs[i % bgs.length]);
          tl.set(w, { opacity: 0 }, 0);
          tl.set(w, { opacity: 1 }, t);
          if (i < ws.length - 1) tl.set(w, { opacity: 0 }, t + st);
          tl.fromTo(w.querySelector('.vm-pwt'), { scale: 1.45, filter: 'blur(14px)' }, { scale: 1, filter: 'blur(0px)', duration: .3, ease: 'expo.out' }, t);
          cue(t, 'hit', i === 0 ? .7 : .5);
        });
      },
    },
    // giant tickers of text crossing the screen, with an optional statement on top
    marquee: {
      dur: function (e) { return e.text ? 4 : 3.2; },
      build: function (e) {
        var rows = e.rows || [e.text || ''];
        return '<div class="vm-mq">' + rows.map(function (r, i) {
          var cell = '<span>' + em(r) + '</span><i></i>';
          return '<div class="vm-row vm-row-' + (i % 3) + '"><div class="vm-track">' + new Array(7).join(cell) + '</div></div>';
        }).join('') + '</div>' + (e.text && e.rows ? '<h1 class="vm-title vm-fit size-l vm-mq-title">' + lines(e.text) + '</h1>' : '');
      },
      animate: function (n, e, t0, dur) {
        n.querySelectorAll('.vm-row').forEach(function (r, i) {
          var dir = i % 2 ? 1 : -1;
          tl.fromTo(r, { xPercent: -dir * 60, opacity: 0 }, { xPercent: 0, opacity: 1, duration: .8, ease: 'expo.out' }, t0 + i * .08);
          tl.fromTo(r.querySelector('.vm-track'), { x: dir < 0 ? 0 : -1400 }, { x: dir < 0 ? -1400 : 0, duration: dur, ease: 'none' }, t0);
        });
        var title = n.querySelector('.vm-mq-title');
        if (title) { enter(title, t0 + .45, { y: 0, scale: .9 }, { duration: .5, ease: 'back.out(2)' }); revealLines(title, t0 + .45); cue(t0 + .45, 'hit', .5); }
        cue(t0, 'whoosh', .45);
      },
    },
    // phones and screens in 3D, each one playing another Vectyo Motion video, live
    showcase: {
      dur: function (e) { return 2.2 + (e.items || []).length * .6 + (e.title ? .6 : 0); },
      build: function (e) {
        return (e.label ? '<div class="vm-label vm-sc-label">' + em(e.label) + '</div>' : '') +
          (e.title ? '<h2 class="vm-title vm-fit size-m vm-sc-title">' + lines(e.title) + '</h2>' : '') +
          '<div class="vm-sc"><div class="vm-sc-orbit">' + (e.items || []).map(function (p) {
            var f = p.format || 'vertical';
            return '<div class="vm-sc-item vm-sc-' + f + '"><div class="vm-sc-dev"><div class="vm-sc-screen">' +
              (p.srcdoc ? '<iframe class="vm-sc-if" scrolling="no" tabindex="-1" aria-hidden="true"></iframe>' : (p.image ? '<img class="vm-shot" src="' + p.image + '" alt="">' : (p.html || ''))) +
              '<div class="vm-glare"></div></div></div>' + (p.caption ? '<div class="vm-sc-cap">' + em(p.caption) + '</div>' : '') + '</div>';
          }).join('') + '</div></div>' + (e.subtitle ? '<p class="vm-sub vm-sc-sub">' + em(e.subtitle) + '</p>' : '');
      },
      mount: function (n, e, t0) {
        n.querySelectorAll('.vm-sc-if').forEach(function (f, i) {
          var p = (e.items || []).filter(function (x) { return x.srcdoc; })[i];
          f.srcdoc = p.srcdoc;
          embeds.push({ frame: f, start: t0, from: +p.from || 0 });
        });
      },
      animate: function (n, e, t0, dur) {
        var items = n.querySelectorAll('.vm-sc-item'), k = items.length, spread = WIDE ? .3 : (k > 2 ? .27 : .25);
        if (e.label) enter(n.querySelector('.vm-sc-label'), t0 + .1, { y: 0 });
        if (e.title) revealLines(n.querySelector('.vm-sc-title'), t0 + .1);
        items.forEach(function (it, i) {
          var o = i - (k - 1) / 2, t = t0 + .25 + Math.abs(o) * .14;
          tl.set(it, { xPercent: -50, x: o * W * spread, z: -Math.abs(o) * 420, rotationY: -o * 28, rotationZ: o * 1.5 }, 0);
          tl.fromTo(it, { y: H * .7, rotationX: 38, opacity: 0 }, { y: 0, rotationX: 0, opacity: 1, duration: 1.2, ease: 'expo.out' }, t);
          tl.fromTo(it, { yPercent: -50 }, { yPercent: o % 2 ? -53 : -47, duration: dur / 2, ease: 'sine.inOut', yoyo: true, repeat: 1 }, t0);
          cue(t, 'swish', .35);
        });
        tl.fromTo(n.querySelector('.vm-sc-orbit'), { rotationY: 9, rotationX: 6 }, { rotationY: -9, rotationX: 2, duration: dur, ease: 'sine.inOut' }, t0);
        if (e.subtitle) enter(n.querySelector('.vm-sc-sub'), t0 + 1.1, { y: 30 });
      },
    },
    chart: {
      dur: function (e) { return 3.4 + list(e.items).length * .35 + (e.title ? .4 : 0); },
      build: function (e) {
        var xs = list(e.items), kind = e.kind || 'bar', max = e.max || Math.max.apply(null, xs.map(function (x) { return +x[1] || 0; })) || 1;
        var svg = '', W2 = 860, H2 = 640, u = esc(e.unit || '');
        if (kind === 'donut') {
          var tot = xs.reduce(function (a, x) { return a + (+x[1] || 0); }, 0) || 1, acc = 0, r = 230, C = 2 * Math.PI * r;
          svg = '<svg class="vm-chart vm-donut" viewBox="0 0 860 640"><g transform="translate(250 320) rotate(-90)">' + xs.map(function (x, i) {
            var f = (+x[1] || 0) / tot, off = acc; acc += f;
            return '<circle class="vm-seg" data-i="' + i + '" r="' + r + '" fill="none" stroke-width="84" stroke-dasharray="' + (f * C - 6).toFixed(1) + ' ' + C.toFixed(1) + '" stroke-dashoffset="' + (-off * C).toFixed(1) + '" style="stroke:var(--c' + (i % 4) + ')"/>';
          }).join('') + '</g>' + xs.map(function (x, i) {
            return '<g transform="translate(540 ' + (190 + i * 74) + ')"><g class="vm-leg"><rect width="30" height="30" rx="8" style="fill:var(--c' + (i % 4) + ')"/><text x="48" y="25">' + esc(x[0]) + '</text><text class="vm-chart-v" x="300" y="25" text-anchor="end">' + esc(x[2] || Math.round((+x[1] || 0) / tot * 100) + '%') + '</text></g></g>';
          }).join('') + '</svg>';
        } else if (kind === 'line') {
          var pts = xs.map(function (x, i) { return [40 + i * (W2 - 80) / Math.max(1, xs.length - 1), H2 - 110 - (+x[1] || 0) / max * (H2 - 220)]; });
          var d = pts.map(function (p, i) { return (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(' ');
          svg = '<svg class="vm-chart vm-line" viewBox="0 0 860 640"><path class="vm-area" d="' + d + ' L' + pts[pts.length - 1][0].toFixed(1) + ' ' + (H2 - 110) + ' L40 ' + (H2 - 110) + ' Z"/><path class="vm-stroke" d="' + d + '" pathLength="1"/>' +
            pts.map(function (p, i) { return '<g class="vm-pt" data-i="' + i + '"><circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="13"/><text class="vm-chart-v" x="' + p[0].toFixed(1) + '" y="' + (p[1] - 32).toFixed(1) + '" text-anchor="middle">' + esc(xs[i][2] || xs[i][1] + u) + '</text></g>'; }).join('') +
            xs.map(function (x, i) { return '<text class="vm-chart-l" x="' + pts[i][0].toFixed(1) + '" y="' + (H2 - 50) + '" text-anchor="middle">' + esc(x[0]) + '</text>'; }).join('') + '</svg>';
        } else {
          var bw = Math.min(150, (W2 - 40) / xs.length - 30), gap = (W2 - xs.length * bw) / (xs.length + 1);
          svg = '<svg class="vm-chart vm-bars" viewBox="0 0 860 640">' + xs.map(function (x, i) {
            var h = (+x[1] || 0) / max * (H2 - 230), X = gap + i * (bw + gap), hot = e.highlight != null ? e.highlight === i : i === xs.length - 1;
            return '<g class="vm-bar' + (hot ? ' hot' : '') + '" data-i="' + i + '"><rect x="' + X.toFixed(1) + '" y="' + (H2 - 110 - h).toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + h.toFixed(1) + '" rx="18"/>' +
              '<text class="vm-chart-v" x="' + (X + bw / 2).toFixed(1) + '" y="' + (H2 - 140 - h).toFixed(1) + '" text-anchor="middle">' + esc(x[2] || x[1] + u) + '</text>' +
              '<text class="vm-chart-l" x="' + (X + bw / 2).toFixed(1) + '" y="' + (H2 - 50) + '" text-anchor="middle">' + esc(x[0]) + '</text></g>';
          }).join('') + '<line class="vm-axis" x1="20" x2="840" y1="' + (H2 - 108) + '" y2="' + (H2 - 108) + '"/></svg>';
        }
        return head(e, 'm') + svg + (e.caption ? '<p class="vm-sub">' + em(e.caption) + '</p>' : '');
      },
      animate: function (n, e, t0) {
        animHead(n, e, t0);
        var t = t0 + (e.title || e.label ? .7 : .3), kind = e.kind || 'bar';
        enter(n.querySelector('.vm-chart'), t - .2, { y: 30 }, { duration: .5 });
        if (kind === 'donut') {
          n.querySelectorAll('.vm-seg').forEach(function (c, i) {
            var da = c.getAttribute('stroke-dasharray').split(' ');
            tl.fromTo(c, { strokeDasharray: '0 ' + da[1] }, { strokeDasharray: da[0] + ' ' + da[1], duration: .7, ease: 'power3.inOut' }, t + i * .3);
            cue(t + i * .3, 'pop', .35);
          });
          tl.fromTo(n.querySelectorAll('.vm-leg'), { opacity: 0, x: 30 }, { opacity: 1, x: 0, duration: .5, stagger: .3 }, t + .2);
        } else if (kind === 'line') {
          var st = n.querySelector('.vm-stroke');
          tl.fromTo(st, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.6, ease: 'power2.inOut' }, t);
          tl.fromTo(n.querySelector('.vm-area'), { opacity: 0 }, { opacity: 1, duration: .8 }, t + 1);
          tl.fromTo(n.querySelectorAll('.vm-pt'), { opacity: 0, scale: .4 }, { opacity: 1, scale: 1, duration: .4, ease: 'back.out(2)', stagger: 1.6 / Math.max(1, list(e.items).length) }, t + .1);
          cue(t, 'whoosh', .4);
        } else {
          n.querySelectorAll('.vm-bar').forEach(function (g, i) {
            var r = g.querySelector('rect'), v = g.querySelector('.vm-chart-v');
            r.style.transformOrigin = '50% 100%'; r.style.transformBox = 'fill-box';
            tl.fromTo(r, { scaleY: 0 }, { scaleY: 1, duration: .8, ease: 'expo.out' }, t + i * .18);
            tl.fromTo(v, { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: .4 }, t + i * .18 + .4);
            cue(t + i * .18, 'pop', .3);
          });
        }
        if (e.caption) enter(n.querySelector('.vm-sub'), t + 1.4, { y: 20 });
      },
    },
    logo3d: {
      dur: function (e) { return e.text ? 4.6 : 3.8; },
      build: function (e) {
        var src = LOGO.mark || LOGO.vertical || LOGO.horizontal, layer = src ? '<img src="' + src + '" alt="">' : '<b>' + esc(String(B.name || 'V').charAt(0)) + '</b>';
        var depth = e.depth || 28, out = '';
        for (var i = 0; i < depth; i++) out += '<div class="vm-l3-layer' + (i === depth - 1 ? ' front' : '') + '" style="transform:translateZ(' + (i - depth) * 2 + 'px)">' + layer + '</div>';
        return '<div class="vm-l3"><div class="vm-l3-obj">' + out + '</div><div class="vm-l3-shadow"></div></div>' + (e.text ? '<h2 class="vm-title vm-fit size-m">' + lines(e.text) + '</h2>' : '');
      },
      animate: function (n, e, t0, dur) {
        var obj = n.querySelector('.vm-l3-obj');
        tl.fromTo(obj, { rotationY: -200, rotationX: 18, scale: .4, opacity: 0 }, { rotationY: 0, rotationX: 0, scale: 1, opacity: 1, duration: 1.8, ease: 'expo.out' }, t0 + .1);
        tl.fromTo(obj, { rotationY: 0 }, { rotationY: -18, duration: dur - 1.9, ease: 'sine.inOut' }, t0 + 1.9);
        tl.fromTo(n.querySelector('.vm-l3-shadow'), { opacity: 0, scaleX: .3 }, { opacity: 1, scaleX: 1, duration: 1.4 }, t0 + .3);
        if (e.text) revealLines(n.querySelector('.vm-title'), t0 + 1.4);
        cue(t0 + .1, 'whoosh', .5); cue(t0 + 1.2, 'hit', .45);
      },
    },
    lottie: {
      dur: function (e) { return e.seconds || 4; },
      build: function (e) { return head(e, 'm') + '<div class="vm-lottie"></div>' + (e.caption ? '<p class="vm-sub">' + em(e.caption) + '</p>' : ''); },
      mount: function (n, e, t0) {
        var box = n.querySelector('.vm-lottie');
        if (!window.lottie || !e._data) { box.textContent = 'Lottie animation unavailable'; return; }
        var anim = window.lottie.loadAnimation({ container: box, renderer: 'svg', loop: false, autoplay: false, animationData: e._data });
        var fr = e._data.fr || 30, total = (e._data.op || 60) - (e._data.ip || 0), obj = { t: 0 }, len = e.seconds || 4;
        tl.fromTo(obj, { t: 0 }, { t: len, duration: len, ease: 'none', onUpdate: function () {
          var f = obj.t * fr * (e.speed || 1);
          f = e.loop === false ? Math.min(f, total - 1) : f % total;
          anim.goToAndStop(f, true);
        } }, t0);
      },
      animate: function (n, e, t0) {
        animHead(n, e, t0);
        enter(n.querySelector('.vm-lottie'), t0 + .1, { y: 0, scale: .9 }, { duration: .6 });
        if (e.caption) enter(n.querySelector('.vm-sub'), t0 + .8, { y: 20 });
      },
    },
    intro: {
      dur: function () { return 3.4; },
      build: function (e) {
        return '<div class="vm-brand-big">' + brandMark('vertical', 'vm-logo-big') + '</div><div class="vm-label">' + em(e.label || 'presents') + '</div>' +
          '<h1 class="vm-title vm-fit size-l">' + lines(e.text) + '</h1>';
      },
      animate: function (n, e, t0) {
        enter(n.querySelector('.vm-brand-big'), t0 + .1, { y: 0, scale: .86, filter: 'blur(14px)' }, { duration: 1.2, ease: 'expo.out' });
        enter(n.querySelector('.vm-label'), t0 + .7, { y: 0, letterSpacing: '.6em' }, { letterSpacing: '.3em' });
        revealLines(n.querySelector('.vm-title'), t0 + 1);
        cue(t0 + .1, 'whoosh', .5);
      },
    },
    list: {
      dur: function (e) { return 1.6 + list(e.items).length * .85 + .8; },
      build: function (e) {
        return head(e) + '<ul class="vm-items' + (e.style === 'bad' ? ' bad' : '') + '">' + list(e.items).map(function (x) {
          return '<li><i></i><div><b>' + em(x[0]) + '</b>' + (x[1] ? '<span>' + em(x[1]) + '</span>' : '') + '</div></li>';
        }).join('') + '</ul>';
      },
      animate: function (n, e, t0) {
        animHead(n, e, t0);
        n.querySelectorAll('.vm-items li').forEach(function (li, i) {
          var t = t0 + 1.1 + i * .85;
          enter(li, t, { y: 0, x: -60 }, { duration: .6 });
          tl.fromTo(li.querySelector('i'), { scale: 0 }, { scale: 1, duration: .45, ease: 'back.out(3)' }, t + .1);
          cue(t, 'pop', .4);
        });
      },
    },
    steps: {
      dur: function (e) { return 1.6 + list(e.items).length * 1.1 + .8; },
      build: function (e) {
        return head(e) + '<ol class="vm-steps">' + list(e.items).map(function (x, i) {
          return '<li><span class="n">' + (i + 1) + '</span><div><b>' + em(x[0]) + '</b>' + (x[1] ? '<span>' + em(x[1]) + '</span>' : '') + '</div></li>';
        }).join('') + '</ol>';
      },
      animate: function (n, e, t0) {
        animHead(n, e, t0);
        n.querySelectorAll('.vm-steps li').forEach(function (li, i) {
          var t = t0 + 1.1 + i * 1.1;
          enter(li, t, { y: 50 });
          tl.fromTo(li.querySelector('.n'), { scale: .4, opacity: 0, rotate: -90 }, { scale: 1, opacity: 1, rotate: 0, duration: .7, ease: 'back.out(2.2)' }, t);
          cue(t, 'pop', .45);
        });
      },
    },
    stats: {
      dur: function (e) { return list(e.items).length * 2.4 + .4; },
      build: function (e) {
        return (e.label ? '<div class="vm-label vm-label-top">' + em(e.label) + '</div>' : '') + list(e.items).map(function (x) {
          return '<div class="vm-stat"><div class="k"></div><div class="v">' + em(x[1] || '') + '</div>' + (x[2] ? '<div class="d">' + em(x[2]) + '</div>' : '') + '</div>';
        }).join('');
      },
      animate: function (n, e, t0, dur) {
        var xs = list(e.items), step = (dur - .4) / xs.length;
        if (e.label) enter(n.querySelector('.vm-label'), t0 + .1, { y: 0 });
        n.querySelectorAll('.vm-stat').forEach(function (nu, i) {
          var t = t0 + .3 + i * step;
          tl.set(nu, { opacity: 0 }, t0);
          enter(nu, t, { y: 0, scale: .7, filter: 'blur(16px)' }, { duration: .7, ease: 'back.out(1.6)' });
          countUp(nu.querySelector('.k'), xs[i][0], t);
          cue(t, 'pop', .55);
          if (i < xs.length - 1) tl.fromTo(nu, { opacity: 1, scale: 1, filter: 'blur(0px)' }, { opacity: 0, scale: 1.08, filter: 'blur(10px)', duration: .35, ease: 'power2.in' }, t + step - .4);
        });
      },
    },
    screens: {
      dur: function (e) { return .6 + list(e.items).length * 3; },
      build: function (e) {
        var xs = e.items || [];
        return '<div class="vm-scr-texts">' + (e.label ? '<div class="vm-label">' + em(e.label) + '</div>' : '') + xs.map(function (p) {
          return '<div class="vm-scr-txt"><h2 class="vm-title vm-fit size-m">' + lines(p.title || '') + '</h2>' + (p.text ? '<p class="vm-sub">' + em(p.text) + '</p>' : '') + '</div>';
        }).join('') + '</div><div class="vm-scr-devices">' + xs.map(function (p) {
          return '<div class="vm-device' + (p.frame === 'laptop' ? ' is-laptop' : '') + '">' + device(p) + '</div>';
        }).join('') + '</div>';
      },
      animate: function (n, e, t0, dur) {
        var txts = n.querySelectorAll('.vm-scr-txt'), devs = n.querySelectorAll('.vm-device'), step = (dur - .6) / Math.max(1, devs.length);
        if (e.label) enter(n.querySelector('.vm-label'), t0 + .1, { y: 0 });
        devs.forEach(function (d, i) {
          var t = t0 + .3 + i * step;
          tl.set([d, txts[i]], { opacity: 0 }, t0);
          if (i === 0) enter(d, t, { y: 300, rotate: 4 }, { duration: 1.1 });
          else { enter(d, t, { y: 0, x: 160, rotate: 3 }, { duration: .7 }); cue(t, 'click', .6); }
          enter(txts[i], t + .15, { y: 30 }, { duration: .6 });
          if (i < devs.length - 1) {
            tl.fromTo(d, { opacity: 1, x: 0, rotate: 0 }, { opacity: 0, x: -160, rotate: -3, duration: .45, ease: 'power2.in' }, t + step - .3);
            tl.fromTo(txts[i], { opacity: 1, y: 0 }, { opacity: 0, y: -24, duration: .35, ease: 'power2.in' }, t + step - .3);
          }
        });
      },
    },
    code: {
      dur: function (e) { return 2 + Math.min(9, String(e.code || '').length / (e.speed || 38)) + 1.6; },
      build: function (e) {
        var toks = highlight(String(e.code || ''));
        var html = toks.map(function (tk) {
          return tk[1].split('').map(function (ch) {
            return ch === '\n' ? '<span class="ch nl">\n</span>' : '<span class="ch t-' + tk[0] + '">' + esc(ch) + '</span>';
          }).join('');
        }).join('');
        return (e.title ? '<h2 class="vm-title vm-fit size-m">' + lines(e.title) + '</h2>' : '') +
          '<div class="vm-code"><div class="bar"><i></i><i></i><i></i><span>' + esc(e.filename || 'terminal') + '</span></div><pre>' + html + '</pre></div>' +
          (e.caption ? '<p class="vm-sub">' + em(e.caption) + '</p>' : '');
      },
      animate: function (n, e, t0, dur) {
        if (e.title) revealLines(n.querySelector('.vm-title'), t0 + .1);
        enter(n.querySelector('.vm-code'), t0 + .4, { y: 80, scale: .96 }, { duration: .8 });
        var chs = n.querySelectorAll('.vm-code .ch'), typed = { v: 0 }, last = -1, total = chs.length;
        // typing always finishes with time to read it, even when the scene is short (or snapped to the beat)
        var typeDur = Math.max(.5, Math.min(9, total / (e.speed || 38), dur - 2));
        tl.set(chs, { visibility: 'hidden' }, t0);
        tl.fromTo(typed, { v: 0 }, {
          v: total, duration: typeDur, ease: 'none', onUpdate: function () {
            var k = Math.floor(typed.v);
            if (k === last) return;
            for (var i = 0; i < total; i++) { chs[i].style.visibility = i < k ? 'visible' : 'hidden'; chs[i].classList.toggle('caret', i === k - 1); }
            last = k;
          },
        }, t0 + 1);
        for (var c = 0; c < 6; c++) cue(t0 + 1 + c * typeDur / 6, 'click', .22);
        if (e.caption) enter(n.querySelector('.vm-sub'), t0 + 1 + typeDur + .2);
      },
    },
    quote: {
      dur: function (e) { return 2.6 + String(e.text || '').length / 22; },
      build: function (e) {
        return '<div class="vm-quote-mark">“</div><blockquote class="vm-fit">' + em(e.text) + '</blockquote>' + (e.author ? '<div class="vm-author">' + em(e.author) + '</div>' : '');
      },
      animate: function (n, e, t0) {
        enter(n.querySelector('.vm-quote-mark'), t0 + .1, { y: 0, scale: .6 }, { ease: 'back.out(2)' });
        enter(n.querySelector('blockquote'), t0 + .35, { y: 30, filter: 'blur(10px)' }, { duration: 1 });
        if (e.author) enter(n.querySelector('.vm-author'), t0 + 1.1, { y: 10 });
      },
    },
    chat: {
      dur: function (e) { return 1.2 + list(e.items).length * 1.25 + 1; },
      build: function (e) {
        return (e.title ? '<h2 class="vm-title vm-fit size-m">' + lines(e.title) + '</h2>' : '') +
          '<div class="vm-chat"><div class="head"><span class="av">' + esc(String(e.name || 'C').charAt(0)) + '</span><div><b>' + em(e.name || 'Customer') + '</b><small>' + esc(e.status || 'online') + '</small></div></div>' +
          '<div class="body">' + list(e.items).map(function (x) {
            var ours = /^(us|we|me|brand|business|you)$/i.test(x[0]);
            return '<div class="bubble' + (ours ? ' ours' : '') + '">' + em(x[1] || '') + '</div>';
          }).join('') + '</div></div>';
      },
      animate: function (n, e, t0) {
        if (e.title) revealLines(n.querySelector('.vm-title'), t0 + .1);
        enter(n.querySelector('.vm-chat'), t0 + .3, { y: 80 }, { duration: .8 });
        n.querySelectorAll('.bubble').forEach(function (b, i) {
          var t = t0 + 1.1 + i * 1.25;
          enter(b, t, { y: 20, scale: .85 }, { duration: .45, ease: 'back.out(1.8)' });
          cue(t, 'pop', .45);
        });
      },
    },
    compare: {
      dur: function (e) { return 2.2 + (list((e.before || {}).items).length + list((e.after || {}).items).length) * .6 + 1; },
      build: function (e) {
        function block(b, cls) {
          b = b || {};
          return '<div class="vm-block ' + cls + '"><div class="vm-label">' + em(b.title || (cls === 'before' ? 'Before' : 'After')) + '</div><ul>' +
            list(b.items).map(function (x) { return '<li>' + em(x[0]) + '</li>'; }).join('') + '</ul></div>';
        }
        return (e.title ? '<h2 class="vm-title vm-fit size-m">' + lines(e.title) + '</h2>' : '') + '<div class="vm-blocks">' + block(e.before, 'before') + block(e.after, 'after') + '</div>';
      },
      animate: function (n, e, t0) {
        if (e.title) revealLines(n.querySelector('.vm-title'), t0 + .1);
        var t = t0 + .8;
        ['.before', '.after'].forEach(function (s, k) {
          var b = n.querySelector(s);
          enter(b, t, { y: 40 });
          if (k === 1) cue(t, 'whoosh', .4);
          b.querySelectorAll('li').forEach(function (li, i) { enter(li, t + .3 + i * .6, { y: 0, x: -40 }, { duration: .5 }); cue(t + .3 + i * .6, 'pop', .3); });
          t += .5 + b.querySelectorAll('li').length * .6 + .3;
        });
      },
    },
    logo: {
      dur: function () { return 3.4; },
      build: function (e) {
        return '<div class="vm-logo-solo">' + brandMark('vertical', 'vm-logo-vertical') + '</div>' + '<p class="vm-sub">' + em(e.text || B.signature || '') + '</p>';
      },
      animate: function (n, e, t0) {
        enter(n.querySelector('.vm-logo-solo'), t0 + .2, { y: 0, scale: .8, filter: 'blur(18px)' }, { duration: 1.3, ease: 'expo.out' });
        enter(n.querySelector('.vm-sub'), t0 + 1.2, { y: 20 });
        cue(t0 + .2, 'whoosh', .5);
      },
    },
    outro: {
      dur: function () { return 5; },
      build: function (e) {
        return (e.label ? '<div class="vm-label">' + em(e.label) + '</div>' : '') +
          '<h1 class="vm-title vm-fit size-xl">' + lines(e.text || "Let's *talk*") + '</h1>' +
          (e.subtitle ? '<p class="vm-sub">' + em(e.subtitle) + '</p>' : '') +
          (e.action ? '<div class="vm-action">' + em(e.action) + '</div>' : '') +
          '<div class="vm-outro-logo">' + brandMark('horizontal', 'vm-logo vm-logo-lg') + '</div>' +
          (B.signature || S.signature ? '<div class="vm-signature">' + em(S.signature || B.signature) + '</div>' : '');
      },
      animate: function (n, e, t0) {
        if (e.label) enter(n.querySelector('.vm-label'), t0 + .1, { y: 0 });
        var k = revealLines(n.querySelector('.vm-title'), t0 + .2);
        var t = t0 + .5 + k * .28;
        if (e.subtitle) { enter(n.querySelector('.vm-sub'), t); t += .4; }
        if (e.action) { enter(n.querySelector('.vm-action'), t, { y: 30, scale: .9 }, { ease: 'back.out(1.8)' }); cue(t, 'click', .6); t += .4; }
        enter(n.querySelector('.vm-outro-logo'), t + .2, { y: 40 }, { duration: 1 });
        enter(n.querySelector('.vm-signature'), t + .8, { y: 0 });
      },
    },
  };

  // ---------- timeline ----------
  // ---------- photos and video behind a scene ----------
  // a video is exported as numbered frames (build.py does it with ffmpeg) so every frame is exact
  var sequences = [], pending = [];
  function mediaLayer(n, m, t0, dur) {
    var wrap = el('div', 'vm-media'), img = el('img'), shade = el('div', 'vm-shade');
    img.alt = '';
    if (m.frames) { img.src = m.frames.dir + '/' + pad(1) + '.jpg'; sequences.push({ img: img, m: m, start: t0, dur: dur, last: 0 }); }
    else img.src = m.image;
    if (m.position) img.style.objectPosition = m.position;
    var dim = m.dim != null ? m.dim : .45;
    shade.style.background = m.shade === 'none' ? 'transparent' : m.shade === 'flat' ? 'rgba(0,0,0,' + dim + ')' :
      'linear-gradient(180deg, rgba(0,0,0,' + (dim * .55) + ') 0%, rgba(0,0,0,' + (dim * .35) + ') 40%, rgba(0,0,0,' + Math.min(.92, dim * 1.6) + ') 100%)';
    if (m.blur) img.style.filter = 'blur(' + m.blur + 'px)';
    wrap.appendChild(img); wrap.appendChild(shade);
    n.insertBefore(wrap, n.firstChild);
    n.classList.add('vm-has-media', 'vm-on-dark');
    var z = m.zoom === false ? null : (m.zoom === 'out' ? [1, 1.12] : [1.12, 1]);
    if (z) tl.fromTo(img, { scale: z[0] }, { scale: z[1], duration: dur, ease: 'none' }, t0);
  }
  function pad(i) { return ('0000' + i).slice(-5); }
  function seekSequences(s) {
    sequences.forEach(function (q) {
      if (s < q.start - .1 || s > q.start + q.dur + .1) return;
      var f = q.m.frames, k = Math.floor(Math.max(0, s - q.start) * f.fps);
      k = q.m.loop === false ? Math.min(k, f.count - 1) : k % f.count;
      if (k + 1 === q.last) return;
      q.last = k + 1; q.img.src = f.dir + '/' + pad(k + 1) + '.jpg';
      if (q.img.decode) pending.push(q.img.decode().catch(function () {}));
    });
  }
  window.vmSettle = function () { var p = pending; pending = []; return Promise.all(p); };

  // ---------- cameras: how the shot moves while a scene is on ----------
  var CAMERAS = {
    push: [{ scale: 1 }, { scale: 1.045 }],
    pull: [{ scale: 1.06 }, { scale: 1 }],
    drift: [{ scale: 1.03, x: -24 }, { scale: 1.03, x: 24 }],
    rise: [{ y: 30, scale: 1.02 }, { y: -30, scale: 1.02 }],
    none: null,
  };
  function camera(cam, kind, t0, dur) {
    var c = CAMERAS[kind] || CAMERAS.push;
    if (c) tl.fromTo(cam, c[0], Object.assign({ duration: dur, ease: 'none' }, c[1]), t0);
  }

  // ---------- transitions: how scene B replaces scene A at second T ----------
  function panel(color) { var p = el('div', 'vm-panel'); p.style.background = color; fx.appendChild(p); tl.set(p, { yPercent: 101 }, 0); return p; }
  var TRANSITIONS = {
    fade: function (A, B, T) {
      tl.fromTo(A, { opacity: 1, y: 0, filter: 'blur(0px)' }, { opacity: 0, y: -50, filter: 'blur(10px)', duration: .45, ease: 'power2.in', immediateRender: false }, T - .45);
      tl.set(B, { opacity: 1 }, T);
      cue(T, 'whoosh', .42);
    },
    cut: function (A, B, T) {
      tl.set(A, { opacity: 0 }, T); tl.set(B, { opacity: 1 }, T);
      tl.fromTo(B, { scale: 1.08 }, { scale: 1, duration: .45, ease: 'expo.out', immediateRender: false }, T);
      cue(T, 'hit', .35);
    },
    flash: function (A, B, T) {
      TRANSITIONS.cut(A, B, T); flash(T, '#FFFFFF', .7);
    },
    slide: function (A, B, T) {
      tl.fromTo(A, { y: 0, filter: 'blur(0px)' }, { y: -H * .45, filter: 'blur(14px)', duration: .32, ease: 'power3.in', immediateRender: false }, T - .32);
      tl.set(A, { opacity: 0 }, T); tl.set(B, { opacity: 1 }, T);
      tl.fromTo(B, { y: H * .45, filter: 'blur(14px)' }, { y: 0, filter: 'blur(0px)', duration: .5, ease: 'expo.out', immediateRender: false }, T);
      cue(T - .25, 'swish', .55);
    },
    zoom: function (A, B, T) {
      tl.fromTo(A, { scale: 1, opacity: 1, filter: 'blur(0px)' }, { scale: 1.6, opacity: 0, filter: 'blur(18px)', duration: .32, ease: 'power2.in', immediateRender: false }, T - .32);
      tl.set(B, { opacity: 1 }, T);
      tl.fromTo(B, { scale: .7, filter: 'blur(18px)' }, { scale: 1, filter: 'blur(0px)', duration: .55, ease: 'expo.out', immediateRender: false }, T);
      cue(T - .3, 'whoosh', .5);
    },
    whip: function (A, B, T) {
      tl.fromTo(A, { x: 0, filter: 'blur(0px)', skewX: 0 }, { x: -W * .9, filter: 'blur(30px)', skewX: 8, duration: .2, ease: 'power2.in', immediateRender: false }, T - .2);
      tl.set(A, { opacity: 0 }, T); tl.set(B, { opacity: 1 }, T);
      tl.fromTo(B, { x: W * .9, filter: 'blur(30px)', skewX: -8 }, { x: 0, filter: 'blur(0px)', skewX: 0, duration: .34, ease: 'power3.out', immediateRender: false }, T);
      cue(T - .18, 'swish', .6);
    },
    wipe: function (A, B, T) {
      var p2 = panel(THEME.secondary || THEME.beam1), p1 = panel(THEME.primary);
      tl.fromTo(p2, { yPercent: 101 }, { yPercent: 0, duration: .3, ease: 'power3.in', immediateRender: false }, T - .4);
      tl.fromTo(p1, { yPercent: 101 }, { yPercent: 0, duration: .3, ease: 'power3.in', immediateRender: false }, T - .3);
      tl.set(A, { opacity: 0 }, T); tl.set(B, { opacity: 1 }, T);
      tl.fromTo(p1, { yPercent: 0 }, { yPercent: -101, duration: .4, ease: 'power3.out', immediateRender: false }, T);
      tl.fromTo(p2, { yPercent: 0 }, { yPercent: -101, duration: .4, ease: 'power3.out', immediateRender: false }, T + .08);
      tl.fromTo(B, { y: 120 }, { y: 0, duration: .6, ease: 'expo.out', immediateRender: false }, T);
      cue(T - .4, 'whoosh', .55);
    },
    circle: function (A, B, T) {
      B.classList.add('vm-opaque');
      tl.set(B, { opacity: 1 }, T);
      tl.fromTo(B, { clipPath: 'circle(0% at 50% 50%)' }, { clipPath: 'circle(75% at 50% 50%)', duration: .6, ease: 'power3.inOut', immediateRender: false }, T);
      tl.set(B, { clipPath: 'circle(150% at 50% 50%)' }, T + .6);
      tl.set(A, { opacity: 0 }, T + .6);
      cue(T, 'whoosh', .5);
    },
  };
  TRANSITIONS.up = TRANSITIONS.slide;

  // ---------- particles: seeded, so every frame is a pure function of time ----------
  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; var r = Math.imul(seed ^ seed >>> 15, 1 | seed); r = r + Math.imul(r ^ r >>> 7, 61 | r) ^ r; return ((r ^ r >>> 14) >>> 0) / 4294967296; }; }
  var FX = {
    confetti: function (ctx, ps, s, w, h) {
      ps.forEach(function (p) {
        var tt = s - p.delay; if (tt < 0) return;
        var x = w / 2 + p.vx * tt * 60, y = h * .42 + (p.vy * tt + 900 * tt * tt) * 1.0;
        if (y > h + 40) return;
        ctx.save(); ctx.translate(x + Math.sin(tt * p.wob) * 30, y); ctx.rotate(p.rot + tt * p.spin); ctx.scale(1, Math.cos(tt * p.flip));
        ctx.fillStyle = p.col; ctx.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2); ctx.restore();
      });
    },
    sparkles: function (ctx, ps, s, w, h) {
      ps.forEach(function (p) {
        var k = Math.max(0, Math.sin((s + p.delay * 7) * p.spin * .5)); if (k < .05) return;
        var x = p.x * w, y = p.y * h, r = p.size * .9 * k;
        ctx.save(); ctx.translate(x, y); ctx.globalAlpha = k; ctx.fillStyle = p.col;
        ctx.beginPath(); ctx.moveTo(0, -r); ctx.quadraticCurveTo(0, 0, r, 0); ctx.quadraticCurveTo(0, 0, 0, r); ctx.quadraticCurveTo(0, 0, -r, 0); ctx.quadraticCurveTo(0, 0, 0, -r); ctx.fill(); ctx.restore();
      });
    },
    snow: function (ctx, ps, s, w, h) {
      ps.forEach(function (p) {
        var y = ((p.y * (h + 80) + s * (40 + p.size * 6)) % (h + 80)) - 40, x = p.x * w + Math.sin(s * .8 + p.rot * 10) * 30;
        ctx.globalAlpha = .45 + p.size / 40; ctx.fillStyle = '#FFFFFF'; ctx.beginPath(); ctx.arc(x, y, p.size / 3, 0, 6.283); ctx.fill();
      });
      ctx.globalAlpha = 1;
    },
    bubbles: function (ctx, ps, s, w, h) {
      ps.forEach(function (p) {
        var y = h + 60 - ((p.y * (h + 120) + s * (60 + p.size * 4)) % (h + 120)), x = p.x * w + Math.sin(s * 1.2 + p.rot * 10) * 24;
        ctx.globalAlpha = .55; ctx.strokeStyle = p.col; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, p.size, 0, 6.283); ctx.stroke();
      });
      ctx.globalAlpha = 1;
    },
    dust: function (ctx, ps, s, w, h) {
      ps.forEach(function (p) {
        var x = (p.x * w + s * p.vx * 8 + w) % w, y = (p.y * h - s * 14 + h) % h;
        ctx.globalAlpha = .25 + .35 * Math.abs(Math.sin(s + p.rot * 6)); ctx.fillStyle = p.col; ctx.beginPath(); ctx.arc(x, y, p.size / 6, 0, 6.283); ctx.fill();
      });
      ctx.globalAlpha = 1;
    },
  };
  function particles(n, kind, t0, dur, seed) {
    var draw = FX[kind]; if (!draw) { console.error('[vectyo-motion] Unknown fx:', kind, '— try:', Object.keys(FX).join(', ')); return; }
    var c = el('canvas', 'vm-particles'); c.width = W; c.height = H; n.appendChild(c);
    var ctx = c.getContext('2d'), R = rng(seed || 7), cols = [T.primary, T.accent, T.secondary || T.beam1, '#FFFFFF', T.beam2];
    var count = { confetti: 140, sparkles: 26, snow: 90, bubbles: 30, dust: 70 }[kind] || 40;
    var ps = [];
    for (var i = 0; i < count; i++) ps.push({ x: R(), y: R(), vx: (R() - .5) * 26, vy: -900 - R() * 900, size: 10 + R() * 26, rot: R() * 6.28, spin: 2 + R() * 8, flip: 3 + R() * 9, wob: 2 + R() * 4, delay: R() * .25, col: cols[i % cols.length] });
    var clock = { s: 0 };
    tl.fromTo(clock, { s: 0 }, { s: dur, duration: dur, ease: 'none', onUpdate: function () { ctx.clearRect(0, 0, W, H); if (clock.s > 0 && clock.s < dur) draw(ctx, ps, clock.s, W, H); } }, t0);
  }

  // ---------- plugins: extra scene types and particle effects from your own .js files ----------
  (window.VMPlugins || []).forEach(function (plugin) {
    plugin({
      scene: function (name, def) { TYPES[name] = def; }, fx: function (name, fn) { FX[name] = fn; },
      tl: tl, el: el, esc: esc, em: em, lines: lines, list: list, enter: enter, revealLines: revealLines, flash: flash, cue: cue,
      countUp: countUp, head: head, animHead: animHead, theme: T, brand: B, beat: BEAT, width: W, height: H,
    });
  });

  var t = 0;
  var scenes = S.scenes || [];
  var marks = [], built = [], drop = null;
  scenes.forEach(function (e, i) {
    var type = TYPES[e.type];
    if (!type) { console.error('[vectyo-motion] Unknown scene type:', e.type, '— valid types:', Object.keys(TYPES).join(', ')); return; }
    var dur = e.beats && BEAT ? e.beats * BEAT : snap(e.dur || +type.dur(e).toFixed(2));
    var n = el('section', 'vm-scene vm-scene-' + e.type + (e.align === 'left' ? ' vm-left' : '') + (e.className ? ' ' + e.className : ''));
    var cam = el('div', 'vm-cam', type.build(e));
    n.appendChild(cam);
    applyBg(n, e.bg);
    if (e.media) mediaLayer(n, e.media, t, dur);
    layers.appendChild(n);
    if (type.mount) type.mount(n, e, t);
    // every animated property is set at second 0, so seeking back and forth always gives the same frame
    tl.set(n, { opacity: 0, x: 0, y: 0, scale: 1, skewX: 0, filter: 'blur(0px)', clipPath: 'circle(150% at 50% 50%)' }, 0);
    tl.set(cam, { x: 0, y: 0, scale: 1 }, 0);
    camera(cam, e.camera || S.camera || 'push', t, dur);
    type.animate(n, e, t, dur);
    if (e.fx) particles(n, e.fx, t, dur, i + 1);
    if (e.drop && drop == null) drop = t;
    marks.push({ type: e.type, start: +t.toFixed(3), dur: +dur.toFixed(3) });
    built.push({ n: n, e: e, start: t });
    t += dur;
  });
  built.forEach(function (b, i) {
    if (i === 0) { tl.set(b.n, { opacity: 1 }, 0); cue(.15, 'whoosh', .3); return; }
    var kind = b.e.transition || S.transition || 'fade';
    (TRANSITIONS[kind] || TRANSITIONS.fade).call(null, built[i - 1].n, b.n, b.start);
  });
  var DURATION = +(t + (S.tail != null ? S.tail : .6)).toFixed(2);

  // ---------- captions: a few words at a time, the word being said lights up ----------
  function captionWords(c) {
    var out = [];
    (c || []).forEach(function (x) {
      if (Array.isArray(x)) {           // [start, end, "a whole line"]: words spread over the line
        var ws = String(x[2] || '').split(/\s+/).filter(Boolean), tot = 0;
        ws.forEach(function (w) { tot += w.length + 2; });
        var at = +x[0];
        ws.forEach(function (w) { var d = (w.length + 2) / tot * (x[1] - x[0]); out.push({ w: w, t: at, e: at + d }); at += d; });
      } else if (x && x.w) out.push({ w: x.w, t: +x.t, e: +x.e });
    });
    return out;
  }
  var capWords = captionWords(S.captions);
  if (capWords.length) {
    var capStyle = S.captionStyle || 'pop', capBox = el('div', 'vm-captions vm-cap-' + capStyle), groups = [], g = null;
    stage.insertBefore(capBox, vignette);
    capWords.forEach(function (w, i) {
      var prev = capWords[i - 1];
      if (!g || g.chars + w.w.length > (S.captionChars || 18) || (prev && w.t - prev.e > .6) || /[.!?…]$/.test(prev ? prev.w : '')) {
        g = { words: [], chars: 0 }; groups.push(g);
      }
      g.words.push(w); g.chars += w.w.length + 1;
    });
    // no lonely last word: it joins the line before when they belong to the same sentence
    for (var gi = groups.length - 1; gi > 0; gi--) {
      var cur = groups[gi], before = groups[gi - 1], lastB = before.words[before.words.length - 1];
      if (cur.words.length === 1 && cur.words[0].t - lastB.e < .6 && !/[.!?…]$/.test(lastB.w) && before.chars + cur.chars <= (S.captionChars || 18) + 8) {
        before.words = before.words.concat(cur.words); before.chars += cur.chars; groups.splice(gi, 1);
      }
    }
    groups.forEach(function (gr, gi) {
      var line = el('div', 'vm-cap-line'), start = gr.words[0].t, next = groups[gi + 1];
      var end = Math.min(next ? next.words[0].t : Infinity, gr.words[gr.words.length - 1].e + .5);
      gr.words.forEach(function (w) {
        var sp = el('span', 'vm-cap-w', esc(w.w)); line.appendChild(sp); line.appendChild(document.createTextNode(' '));
        // the highlight takes the colours of the scene on screen at that word, so it never vanishes into the background
        var on = null;
        built.forEach(function (b) { if (b.start <= w.t + 1e-6) on = b; });
        var pill = on && on.n.style.getPropertyValue('--pill'), onPill = on && on.n.style.getPropertyValue('--on-pill');
        sp.style.setProperty('--pill', pill || T.primary);
        sp.style.setProperty('--on-pill', onPill || T.onPrimary || '#FFFFFF');
        if (capStyle !== 'clean') {
          tl.set(sp, { color: 'var(--cap-dim)', backgroundColor: 'rgba(0,0,0,0)' }, 0);
          tl.set(sp, capStyle === 'karaoke' ? { color: 'var(--cap-on)' } : { color: 'var(--on-pill)', backgroundColor: 'var(--pill)' }, w.t);
          if (capStyle === 'pop') {
            tl.set(sp, { color: 'var(--cap-text)', backgroundColor: 'rgba(0,0,0,0)' }, w.e + .04);
            tl.fromTo(sp, { scale: 1.18 }, { scale: 1, duration: .16, ease: 'back.out(3)' }, w.t);
          }
        }
      });
      capBox.appendChild(line);
      tl.set(line, { opacity: 0 }, 0);
      tl.set(line, { opacity: 1 }, start);
      tl.fromTo(line, { y: 26, scale: .92 }, { y: 0, scale: 1, duration: .22, ease: 'back.out(2)' }, start);
      tl.set(line, { opacity: 0 }, end);
    });
  }

  // living backdrop for the whole video
  tl.fromTo('#vm-halo', { scale: .9, opacity: .75 }, { scale: 1.15, opacity: 1, duration: DURATION, ease: 'sine.inOut' }, 0);
  tl.fromTo('#vm-beam1', { x: -420 }, { x: 420, duration: DURATION, ease: 'none' }, 0);
  tl.fromTo('#vm-beam2', { x: 420 }, { x: -420, duration: DURATION, ease: 'none' }, 0);
  [['#vm-blob1', 260, -180], ['#vm-blob2', -240, 220], ['#vm-blob3', 180, 260]].forEach(function (b, i) {
    tl.fromTo(b[0], { x: 0, y: 0, scale: 1 }, { x: b[1], y: b[2], scale: 1.25, duration: 4 + i * 1.3, ease: 'sine.inOut', repeat: Math.ceil(DURATION / (4 + i * 1.3)), yoyo: true }, 0);
  });
  tl.fromTo('#vm-grid i', { backgroundPosition: '0px 0px' }, { backgroundPosition: '0px ' + Math.round(DURATION * 60) + 'px', duration: DURATION, ease: 'none' }, 0);
  tl.fromTo('#vm-letter', { scale: 1.08, opacity: 0 }, { scale: 1, opacity: 1, duration: 3 }, 0);
  if (bar) tl.fromTo('#vm-progress i', { scaleX: 0 }, { scaleX: 1, duration: DURATION, ease: 'none' }, 0);

  cues.sort(function (a, b) { return a.t - b.t; });
  var last = built.length ? built[built.length - 1].start : 0;
  window.VM = { width: W, height: H, fps: FPS, duration: DURATION, cues: cues, scenes: marks, title: S.title || '',
    bpm: BPM || null, drop: drop, end: built.length > 1 ? +last.toFixed(3) : null, music: S._music || null, voice: S._voice || null, grade: S.grade || null };
  // colour grade: the export applies the real one with ffmpeg; the browser shows a close approximation
  var GRADE_CSS = { warm: 'sepia(.14) saturate(1.1) hue-rotate(-4deg)', cool: 'saturate(1.02) hue-rotate(6deg) brightness(1.02)',
    film: 'contrast(1.06) saturate(.9) sepia(.08)', vivid: 'saturate(1.28) contrast(1.05)', bw: 'grayscale(1) contrast(1.1)', matte: 'contrast(.9) brightness(1.04) saturate(.9)' };
  if (S.grade && GRADE_CSS[S.grade] && !exporting) stage.style.filter = GRADE_CSS[S.grade];
  window.vmSeek = function (s) {
    s = Math.max(0, Math.min(s, DURATION));
    tl.pause(); tl.seek(s, false);
    seekSequences(s);
    // videos inside the video follow the same clock (and loop)
    embeds.forEach(function (m) {
      var w = m.frame.contentWindow;
      if (!w || !w.vmSeek || !w.VM || s < m.start - .5) return;
      var d = w.VM.duration, lt = m.from + Math.max(0, s - m.start);
      w.vmSeek(lt % d);
    });
  };

  // ---------- titles that always fit ----------
  // sets a font size so the text fills a share of its box's width, without getting too tall
  function fillWidth(n, boxW, boxH, max) {
    n.style.fontSize = '100px';
    var w = n.scrollWidth || 1, h = n.offsetHeight || 1;
    n.style.fontSize = Math.min(100 * boxW / w, 100 * boxH / h, max) + 'px';
  }
  function fit() {
    document.querySelectorAll('.vm-pwt').forEach(function (n) {
      var box = n.parentNode; fillWidth(n, box.clientWidth * .86, box.clientHeight * .5, 900);
    });
    document.querySelectorAll('.vm-fill').forEach(function (h) {
      var ls = h.querySelectorAll('.vm-li'), each = (LOW ? 880 : WIDE ? 760 : 1180) / Math.max(1, ls.length);
      ls.forEach(function (li) { li.classList.add('vm-nowrap'); fillWidth(li, h.clientWidth * .98, each, LOW ? 300 : 360); });
    });
    document.querySelectorAll('.vm-fit').forEach(function (n) {
      var cs = getComputedStyle(n), fs = parseFloat(cs.fontSize), max = parseFloat(cs.maxHeight) || Infinity, turns = 0;
      while (turns++ < 40 && (n.scrollWidth > n.clientWidth + 2 || n.scrollHeight > max + 2)) {
        fs *= .95; n.style.fontSize = fs + 'px';
      }
    });
  }

  // ---------- preview ----------
  var CTRL = embedded ? 0 : 64;
  function scale() {
    if (exporting) return;
    var s = Math.min(innerWidth / W, (innerHeight - CTRL) / H) * (embedded ? 1 : .98);
    stage.style.transform = 'scale(' + s + ')';
  }
  addEventListener('resize', scale); scale();

  var imgs = Array.prototype.slice.call(document.images);
  Promise.all([document.fonts.ready].concat(imgs.map(function (im) {
    return im.complete ? 1 : new Promise(function (ok) { im.onload = im.onerror = ok; });
  }))).then(function () {
    // wait for the videos inside the video (at most 30 s, so a broken one never blocks the render)
    var until = Date.now() + 30000;
    return Promise.all(embeds.map(function (m) {
      return new Promise(function (ok) {
        (function poll() { var w = m.frame.contentWindow; if ((w && w.vmReady) || Date.now() > until) ok(); else setTimeout(poll, 60); })();
      });
    }));
  }).then(function () {
    fit();
    window.vmSeek(0);
    window.vmReady = true;
    if (exporting || passive) return;
    var playing = true, base = performance.now(), from = 0, now = 0;
    var ctr = null, play, scrub, clock;
    if (!embedded) {
      ctr = el('div'); ctr.id = 'vm-controls';
      ctr.innerHTML = '<button type="button" id="vm-play" aria-label="Play or pause">❚❚</button><input type="range" id="vm-scrub" min="0" max="' + DURATION + '" step="0.01" value="0" aria-label="Timeline">' +
        '<span id="vm-clock">0.0 / ' + DURATION.toFixed(1) + ' s</span><span id="vm-brand">Vectyo Motion</span>';
      document.body.appendChild(ctr);
      play = ctr.querySelector('#vm-play'); scrub = ctr.querySelector('#vm-scrub'); clock = ctr.querySelector('#vm-clock');
    }
    function paint(s) {
      now = s; window.vmSeek(s);
      if (ctr) { scrub.value = s; clock.textContent = s.toFixed(1) + ' / ' + DURATION.toFixed(1) + ' s'; }
    }
    function toggle() { playing = !playing; if (play) play.textContent = playing ? '❚❚' : '▶'; from = now; base = performance.now(); }
    (function loop(n) {
      if (playing) paint((from + (n - base) / 1000) % DURATION);
      requestAnimationFrame(loop);
    })(base);
    if (ctr) {
      play.onclick = toggle;
      scrub.oninput = function () { playing = false; play.textContent = '▶'; paint(+scrub.value); };
    }
    addEventListener('keydown', function (ev) { if (ev.code === 'Space') { ev.preventDefault(); toggle(); } });
    window.vmPlayer = { toggle: toggle, seek: function (s) { playing = false; paint(s); }, play: function () { if (!playing) toggle(); } };
  });
})();
