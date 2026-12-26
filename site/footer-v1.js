(async () => {
  const canvas = document.querySelector('#oab-foot canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  // Sample the glyph outlines once. Only the pixel opacity changes on each pass.
  const mask = document.createElement('canvas');
  mask.width = 180; mask.height = 26;
  const pen = mask.getContext('2d');
  const logo = document.querySelector('#oab-foot .ft-brand img');
  try { await logo.decode(); } catch { return; }
  function spiral(color) {
    const stamp = document.createElement('canvas');
    stamp.width = stamp.height = 300;
    const brush = stamp.getContext('2d');
    brush.drawImage(logo,0,0,300,300);
    brush.globalCompositeOperation = 'source-in';
    brush.fillStyle = color;
    brush.fillRect(0,0,300,300);
    return stamp;
  }
  const activeLogo = spiral('#b90538');
  pen.font = 'bold 25px Arial, sans-serif';
  pen.letterSpacing = '-1px';
  const label = 'openapply.bot';
  pen.scale(148 / pen.measureText(label).width,1);
  pen.fillText(label,32 / pen.getTransform().a,19);
  const samples = pen.getImageData(0,0,180,26).data;
  const dots = [];
  for(let i=0;i<samples.length/4;i++){
    const alpha=samples[4*i+3];
    if(alpha<55) continue;
    const x=i%180, y=Math.floor(i/180);
    dots.push([x*12,y*12,alpha>170?10:7,x/180*860+Math.random()*180]);
  }
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const panel = canvas.closest('.ft-art');
  const ink = ctx.createLinearGradient(0, 0, canvas.width, 0);
  ink.addColorStop(0, '#b90538');
  ink.addColorStop(.52, '#dc2c4f');
  ink.addColorStop(1, '#d97722');
  const gray = document.createElement('canvas');
  gray.width = canvas.width;
  gray.height = canvas.height;
  const base = gray.getContext('2d');
  base.drawImage(spiral('#d5d2d3'),0,6);
  base.fillStyle = '#d5d2d3';
  for (const [x,y,size] of dots) base.fillRect(x,y,size,size);

  let visible = false, started = false, frame = 0;
  function rest() {
    cancelAnimationFrame(frame);
    frame = 0;
    ctx.clearRect(0,0,canvas.width,canvas.height);
    ctx.globalAlpha = 1;
    ctx.drawImage(gray,0,0);
    canvas.style.removeProperty('--glow');
  }
  function glow(delay = 0) {
    if (!visible || frame || document.hidden || motion.matches) return;
    const start = performance.now() + delay;
    function tick(now) {
      const t = now - start;
      if (t >= 2850) return rest();
      if (t >= 0) {
        const fade = Math.min(1,(2850-t)/800);
        ctx.globalAlpha = 1;
        ctx.drawImage(gray,0,0);
        ctx.globalAlpha = Math.min(1,t/260)*fade;
        ctx.drawImage(activeLogo,0,6);
        ctx.fillStyle = ink;
        for (const [x,y,size,lag] of dots) {
          if (t < lag) continue;
          ctx.globalAlpha = Math.min(1,(t-lag)/220)*fade;
          ctx.fillRect(x,y,size,size);
        }
        canvas.style.setProperty('--glow',String(.21*Math.min(1,t/950)*fade));
      }
      frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
  }
  rest();
  canvas.dataset.ready = 'true';
  panel.dataset.reveal = 'hidden';
  const atEnd = () => {
    const root = document.scrollingElement || document.documentElement;
    return root.scrollTop + root.clientHeight >= root.scrollHeight - 2;
  };
  let wasAtEnd = atEnd();
  let pendingEnd = false;
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting && entry.intersectionRatio >= .18;
    panel.dataset.reveal = visible ? 'shown' : 'hidden';
    if (!visible) { rest(); return; }
    if (!started) {
      started = true;
      glow(520);
    } else if (pendingEnd && atEnd()) glow();
    pendingEnd = false;
  }, {threshold:[0,.18]}).observe(panel);

  // A wheel or swipe at the limit may not dispatch another scroll event.
  window.addEventListener('scroll', () => {
    const end = atEnd();
    if (end && !wasAtEnd) {
      if (visible) glow();
      else pendingEnd = true;
    }
    if (!end) pendingEnd = false;
    wasAtEnd = end;
  }, {passive:true});
  window.addEventListener('wheel', e => {
    if (!e.ctrlKey && e.deltaY && (panel.contains(e.target) || atEnd())) glow();
  }, {passive:true});
  let touchY;
  window.addEventListener('touchstart', e => {
    touchY = e.touches[0].clientY;
  }, {passive:true});
  window.addEventListener('touchmove', e => {
    if (e.touches.length === 1 && Math.abs(e.touches[0].clientY-touchY)>8 &&
        (panel.contains(e.target) || atEnd())) glow();
  }, {passive:true});
  window.addEventListener('keydown', e => {
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey ||
        e.target.closest?.('input, textarea, select, button, [contenteditable]')) return;
    if (['End','PageDown','ArrowDown',' '].includes(e.key) && atEnd()) glow();
  });
  motion.addEventListener('change',rest);
  document.addEventListener('visibilitychange',rest);
})();
