/*!
 * Vectyo Motion — JSON in, motion graphics out.
 * https://github.com/LucianoDuca/vectyo-motion · MIT License
 *
 * Reads a script (the JSON in <script id="vm-script">) and turns it into a seekable GSAP timeline.
 *
 * Contract with the exporter:
 *   window.VM = { width, height, fps, duration, cues, scenes }   cues = sound effects [{ t, type, vol }]
 *   window.vmSeek(t)                                              draws second t (deterministic)
 *   window.vmReady = true                                         once fonts and images are loaded
 *
 * Scene types: title · kinetic · intro · list · steps · stats · screens · code · quote · chat · compare · logo · outro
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
  T.beam1 = T.beam1 || T.primary; T.beam2 = T.beam2 || T.accent;
  var B = Object.assign({}, T.brand || {}, S.brand || {});
  if (S.brand && S.brand.name && !S.brand.logo) { B.logo = null; }
  var vars = {
    '--bg': T.background, '--text': T.text, '--primary': T.primary, '--accent': T.accent, '--on-primary': T.onPrimary,
    '--beam1': T.beam1, '--beam2': T.beam2, '--muted': T.muted, '--screen': T.screen,
    '--f-display': "'" + T.fontDisplay + "', system-ui, sans-serif", '--f-body': "'" + T.fontBody + "', system-ui, sans-serif",
    '--f-mono': "'" + T.fontMono + "', ui-monospace, monospace", '--w-display': T.displayWeight,
    '--surface': T.surface || 'color-mix(in srgb, ' + T.background + ' 80%, #000)', '--em': T.emphasis, '--glow': T.glow != null ? T.glow : 1, '--wordmark-spacing': T.wordmarkSpacing, '--W': W + 'px', '--H': H + 'px',
  };
  Object.keys(vars).forEach(function (k) { root.style.setProperty(k, vars[k]); });
  if (LOW) root.classList.add('vm-low');
  if (WIDE) root.classList.add('vm-wide');
  root.classList.add('vm-fmt-' + (S.format || 'vertical'));

  // ---------- helpers ----------
  function el(tag, cls, html) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  // *word* = accent colour · \n = new line (each line animates on its own)
  function em(t) { return esc(t).replace(/\*(.+?)\*/g, '<em>$1</em>'); }
  function lines(t) {
    return String(t || '').split('\n').map(function (r) { return '<span class="vm-line">' + em(r) + '</span>'; }).join('');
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
  var grain = el('div'); grain.id = 'vm-grain';
  if (T.grain === false) grain.style.display = 'none';
  var bar = S.progress ? el('div') : null;
  if (bar) { bar.id = 'vm-progress'; bar.innerHTML = '<i></i>'; }
  stage.appendChild(back); stage.appendChild(layers); stage.appendChild(grain); if (bar) stage.appendChild(bar);
  frame.appendChild(stage);
  document.body.appendChild(frame);

  var tl = gsap.timeline({ paused: true, defaults: { ease: 'power3.out' } });
  var cues = [];
  function cue(t, type, vol) { cues.push({ t: Math.max(0, +t.toFixed(3)), type: type, vol: vol || .5 }); }
  function enter(sel, t, from, extra) {
    if (!sel) return;
    tl.fromTo(sel, Object.assign({ opacity: 0, y: 40 }, from || {}), Object.assign({ opacity: 1, y: 0, x: 0, scale: 1, rotate: 0, filter: 'blur(0px)', duration: .7 }, extra || {}), t);
  }
  function revealLines(node, t, stagger) {
    var ls = node.querySelectorAll('.vm-line');
    tl.fromTo(ls, { opacity: 0, y: 60, filter: 'blur(14px)' }, { opacity: 1, y: 0, filter: 'blur(0px)', duration: 1, stagger: stagger || .28 }, t);
    return ls.length;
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
          '<h1 class="vm-title vm-fit size-' + (e.size || 'xl') + '">' + lines(e.text) + '</h1>' +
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
          if (i < xs.length - 1) tl.to(nu, { opacity: 0, scale: 1.08, filter: 'blur(10px)', duration: .35, ease: 'power2.in' }, t + step - .4);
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
            tl.to(d, { opacity: 0, x: -160, rotate: -3, duration: .45, ease: 'power2.in' }, t + step - .3);
            tl.to(txts[i], { opacity: 0, y: -24, duration: .35, ease: 'power2.in' }, t + step - .3);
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
        var typeDur = Math.min(9, total / (e.speed || 38));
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
  var t = 0;
  var scenes = S.scenes || [];
  var marks = [];
  scenes.forEach(function (e, i) {
    var type = TYPES[e.type];
    if (!type) { console.error('[vectyo-motion] Unknown scene type:', e.type, '— valid types:', Object.keys(TYPES).join(', ')); return; }
    var dur = e.dur || +type.dur(e).toFixed(2);
    var n = el('section', 'vm-scene vm-scene-' + e.type + (e.className ? ' ' + e.className : ''), type.build(e));
    layers.appendChild(n);
    // y and blur are set from second 0 so the scene is always in the same state when seeking back and forth
    tl.set(n, { opacity: 0, y: 0, filter: 'blur(0px)' }, 0);
    tl.set(n, { opacity: 1 }, t);
    type.animate(n, e, t, dur);
    cue(i === 0 ? .15 : t, 'whoosh', i === 0 ? .3 : .42);
    marks.push({ type: e.type, start: +t.toFixed(2), dur: dur });
    if (i < scenes.length - 1) tl.to(n, { opacity: 0, y: -50, filter: 'blur(10px)', duration: .45, ease: 'power2.in' }, t + dur - .45);
    t += dur;
  });
  var DURATION = +(t + (S.tail != null ? S.tail : .6)).toFixed(2);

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
  tl.to({}, { duration: .01 }, DURATION - .01);

  cues.sort(function (a, b) { return a.t - b.t; });
  window.VM = { width: W, height: H, fps: FPS, duration: DURATION, cues: cues, scenes: marks, title: S.title || '' };
  window.vmSeek = function (s) { tl.pause(); tl.seek(Math.max(0, Math.min(s, DURATION)), false); };

  // ---------- titles that always fit ----------
  function fit() {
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
    fit();
    window.vmSeek(0);
    window.vmReady = true;
    if (exporting) return;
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
