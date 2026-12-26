(() => {
  const canvas = document.querySelector('#oab-foot canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  // Sample the glyph outlines once. Only the pixel opacity changes on each pass.
  const mask = document.createElement('canvas');
  mask.width = 180; mask.height = 26;
  const pen = mask.getContext('2d');
  pen.fillRect(2,2,21,5); pen.fillRect(0,10,27,5); pen.fillRect(2,18,16,5);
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
    dots.push([x*12,y*12,alpha>170?10:7,x/180*1350+Math.random()*320]);
  }
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let frame, start, visible=false;
  function paint(time){
    ctx.clearRect(0,0,2160,312);
    ctx.fillStyle='#2162df';
    for(const [x,y,size,delay] of dots){
      const level = Math.min(1,Math.max(0,(time-delay)/185),Math.max(0,(3770-time)/900));
      ctx.globalAlpha=.065+.935*level;
      const side=size*(.72+.28*level);
      ctx.fillRect(x+(12-side)/2,y+(12-side)/2,side,side);
    }
    canvas.dataset.ready='true';
  }
  function tick(now){
    start ??= now;
    paint((now-start)%4650);
    frame=requestAnimationFrame(tick);
  }
  function sync(){
    cancelAnimationFrame(frame);
    start=undefined;
    if(motion.matches) paint(2300);
    else if(visible && !document.hidden) frame=requestAnimationFrame(tick);
  }
  paint(2300);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;sync()}).observe(canvas);
  motion.addEventListener('change',sync);
  document.addEventListener('visibilitychange',sync);
})();
