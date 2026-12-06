/* A Vectyo Motion plugin: a "countdown" scene (3, 2, 1…) and a "hearts" particle effect. */
(window.VMPlugins = window.VMPlugins || []).push(function (vm) {
  vm.scene('countdown', {
    dur: function (e) { return (e.from || 3) * (vm.beat || .6) + 1; },
    build: function (e) {
      var out = '';
      for (var i = e.from || 3; i > 0; i--) out += '<div class="vm-title" style="position:absolute;font-size:520px">' + i + '</div>';
      return out + '<h1 class="vm-title vm-fit size-l" style="position:absolute">' + vm.lines(e.text || 'Go') + '</h1>';
    },
    animate: function (n, e, t0) {
      var step = vm.beat || .6, nums = n.querySelectorAll('div.vm-title'), last = n.querySelector('h1');
      nums.forEach(function (d, i) {
        vm.tl.fromTo(d, { opacity: 0, scale: 1.6 }, { opacity: 1, scale: 1, duration: .25, ease: 'back.out(2)' }, t0 + i * step);
        vm.tl.set(d, { opacity: 0 }, t0 + (i + 1) * step);
        vm.cue(t0 + i * step, 'click', .6);
      });
      vm.tl.set(last, { opacity: 0 }, 0);
      vm.tl.fromTo(last, { opacity: 0, scale: .6 }, { opacity: 1, scale: 1, duration: .5, ease: 'back.out(2)' }, t0 + nums.length * step);
      vm.cue(t0 + nums.length * step, 'hit', .6);
    },
  });
  vm.fx('hearts', function (ctx, ps, s, w, h) {
    ps.forEach(function (p) {
      var y = h + 60 - ((p.y * (h + 120) + s * (90 + p.size * 5)) % (h + 120)), x = p.x * w + Math.sin(s * 2 + p.rot * 10) * 30;
      ctx.globalAlpha = .8; ctx.fillStyle = p.col; ctx.font = (p.size * 2) + 'px serif'; ctx.fillText('♥', x, y);
    });
    ctx.globalAlpha = 1;
  });
});
