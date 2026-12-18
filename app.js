/* ARVAN AI dashboard - demo-only synthetic candles. No broker connection or orders. */
(() => {
  const host = document.querySelector('.chart');
  const priceEl = document.getElementById('price');
  if (!host || !priceEl) return;
  let tf = 'M5', candles = [], last = 2650;
  const makeData = (count=60) => {
    candles=[]; let p=last;
    for(let i=0;i<count;i++){
      const open=p, move=(Math.random()-.49)*2.8, close=open+move;
      candles.push({open,close,high:Math.max(open,close)+Math.random()*.7,low:Math.min(open,close)-Math.random()*.7});
      p=close;
    }
    last=p; priceEl.textContent=p.toFixed(2);
  };
  host.innerHTML = '<div class="chart-tools" style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px;justify-content:center"><button data-tf="M5">M5</button><button data-tf="M15">M15</button><button data-tf="H1">H1</button><button id="refreshDemo">تازه‌سازی نمونه</button></div><canvas id="demoChart" style="width:100%;height:220px;display:block"></canvas><div style="font-size:11px;color:var(--muted);text-align:center;margin-top:8px">کندل‌های تصادفی آزمایشی — داده زنده نیست</div>';
  const canvas=document.getElementById('demoChart'), ctx=canvas.getContext('2d');
  function draw(){
    const rect=canvas.getBoundingClientRect(), dpr=window.devicePixelRatio||1;
    canvas.width=Math.max(300,rect.width)*dpr; canvas.height=220*dpr;
    ctx.setTransform(dpr,0,0,dpr,0,0);
    const w=canvas.width/dpr,h=220, pad=12;
    const min=Math.min(...candles.map(c=>c.low)), max=Math.max(...candles.map(c=>c.high)), span=max-min||1;
    ctx.clearRect(0,0,w,h);
    ctx.strokeStyle='#24344b';ctx.lineWidth=1;
    for(let i=0;i<5;i++){const y=pad+(h-2*pad)*i/4;ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();}
    const step=(w-2*pad)/candles.length, body=Math.max(2,step*.58);
    candles.forEach((c,i)=>{
      const x=pad+i*step+step/2, y=v=>pad+(max-v)/span*(h-2*pad);
      ctx.strokeStyle=c.close>=c.open?'#32d296':'#ff6b78';ctx.fillStyle=ctx.strokeStyle;
      ctx.beginPath();ctx.moveTo(x,y(c.high));ctx.lineTo(x,y(c.low));ctx.stroke();
      const top=y(Math.max(c.open,c.close)), bottom=y(Math.min(c.open,c.close));
      ctx.fillRect(x-body/2,top,body,Math.max(1,bottom-top));
    });
  }
  host.querySelectorAll('[data-tf]').forEach(btn=>btn.addEventListener('click',()=>{tf=btn.dataset.tf;host.querySelectorAll('[data-tf]').forEach(b=>b.style.borderColor=b===btn?'var(--accent)':'var(--line)');makeData();draw();}));
  document.getElementById('refreshDemo').addEventListener('click',()=>{makeData();draw();});
  window.addEventListener('resize',draw);
  makeData();draw();
})();