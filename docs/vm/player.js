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

  window.VMPlayer = {
    themes: function () { return get('themes.json', true); },
    examples: function () { return get('examples.json', true); },
    // opts.embed hides the controls (for autoplaying cards)
    render: function (iframe, script, opts) {
      opts = opts || {};
      return Promise.all([get('engine.js'), get('engine.css'), get('themes.json', true)]).then(function (r) {
        var js = r[0], css = r[1], themes = r[2];
        var s = JSON.parse(JSON.stringify(script));
        var spec = s.theme || 'vectyo', theme;
        if (typeof spec === 'string') {
          theme = themes[spec];
          if (!theme) throw new Error('Unknown theme "' + spec + '". Try: ' + Object.keys(themes).join(', '));
        } else {
          theme = Object.assign({}, themes[spec.extends || 'vectyo'], spec);
        }
        s.theme = theme;
        var data = JSON.stringify(s).replace(/<\//g, '<\\/');
        var html = '<!doctype html><html><head><meta charset="utf-8">' +
          '<link href="' + esc(theme._fonts) + '" rel="stylesheet"><style>' + css + '</style>' +
          '<script src="https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/gsap.min.js"><\/script></head><body>' +
          (opts.embed ? '<script>window.__vmEmbed=true<\/script>' : '') +
          '<script type="application/json" id="vm-script">' + data + '<\/script><script>' + js + '<\/script></body></html>';
        iframe.srcdoc = html;
      });
    },
  };
})();
