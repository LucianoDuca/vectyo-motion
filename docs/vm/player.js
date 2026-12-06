/* Builds a Vectyo Motion video inside an iframe, straight from a script object — the same
   page that `vmotion build` writes, so what you see here is exactly what gets exported. */
(function () {
  var base = (document.currentScript && document.currentScript.src.replace(/player\.js.*$/, '')) || 'vm/';
  var cache = {};
  function get(name, json) {
    if (!cache[name]) cache[name] = fetch(base + name).then(function (r) { return json ? r.json() : r.text(); });
    return cache[name];
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  // the same page build.py writes; "showcase" items that point to an example ("../05-restaurant") carry it inside
  function page(script, lib, flags, depth) {
    var s = JSON.parse(JSON.stringify(script));
    var spec = s.theme || 'vectyo', theme;
    if (typeof spec === 'string') {
      theme = lib.themes[spec];
      if (!theme) throw new Error('Unknown theme "' + spec + '". Try: ' + Object.keys(lib.themes).join(', '));
    } else {
      theme = Object.assign({}, lib.themes[spec.extends || 'vectyo'], spec);
    }
    s.theme = theme;
    (s.scenes || []).forEach(function (sc) {
      if (sc.type !== 'showcase' || depth > 0) return;
      (sc.items || []).forEach(function (it) {
        var name = it.video && String(it.video).split('/').filter(Boolean).pop(), child = name && lib.examples[name];
        if (!child) return;
        it.format = child.format || 'vertical';
        it.srcdoc = page(child, lib, '<script>window.__vmEmbed=1;window.__vmPassive=1<\/script>', depth + 1);
      });
    });
    var data = JSON.stringify(s).replace(/<\//g, '<\\/');
    return '<!doctype html><html><head><meta charset="utf-8">' +
      '<link href="' + esc(theme._fonts) + '" rel="stylesheet"><style>' + lib.css + '</style>' +
      '<script src="https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/gsap.min.js"><\/script></head><body>' + (flags || '') +
      '<script type="application/json" id="vm-script">' + data + '<\/script><script>' + lib.js + '<\/script></body></html>';
  }

  window.VMPlayer = {
    themes: function () { return get('themes.json', true); },
    examples: function () { return get('examples.json', true); },
    // opts.embed hides the controls (for autoplaying cards)
    render: function (iframe, script, opts) {
      opts = opts || {};
      return Promise.all([get('engine.js'), get('engine.css'), get('themes.json', true), get('examples.json', true)]).then(function (r) {
        var lib = { js: r[0], css: r[1], themes: r[2], examples: r[3] };
        iframe.srcdoc = page(script, lib, opts.embed ? '<script>window.__vmEmbed=true<\/script>' : '', 0);
      });
    },
  };
})();
