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
