'use strict';
(function(){
  const canvas=document.getElementById('hero-scores');if(!canvas)return;
  const score=document.getElementById('hero-score'), vector=document.getElementById('hero-vector');
  const pts=sampleVectors(ecgModel,'wave').map(v=>scoreVector(v,ecgModel).score);
  const ctx=canvas.getContext('2d');if(!ctx)return;
  const W=canvas.width,H=canvas.height, left=56,right=18, top=19,bottom=H-33;
  const lo=Math.floor(Math.min(...pts,0)),hi=Math.ceil(Math.max(...pts,0));const X=i=>left+i*(W-left-right)/(pts.length-1), Y=v=>top+(hi-v)*(bottom-top)/(hi-lo||1);
  function draw(count){
    ctx.clearRect(0,0,W,H);ctx.font='13px monospace';ctx.strokeStyle='#39574e';ctx.fillStyle='#90ac9d';
    for(let val=lo;val<=hi;val++){ctx.beginPath();ctx.moveTo(left,Y(val));ctx.lineTo(W-right,Y(val));ctx.stroke();ctx.fillText(String(val),14,Y(val)+4);}
    for(let i=0;i<pts.length;i+=5){ctx.beginPath();ctx.moveTo(X(i),top);ctx.lineTo(X(i),bottom);ctx.stroke();}
    ctx.fillText('Synthetic input sequence',left,H-8);
    ctx.beginPath();ctx.moveTo(X(0),Y(pts[0]));for(let i=1;i<=count;i++)ctx.lineTo(X(i),Y(pts[i]));
    if(count>0){ctx.lineWidth=2.5;ctx.strokeStyle='#a8e6c4';ctx.stroke();ctx.lineWidth=1;ctx.lineTo(X(count),bottom);ctx.lineTo(X(0),bottom);ctx.closePath();const g=ctx.createLinearGradient(0,top,0,bottom);g.addColorStop(0,'#7dd1b039');g.addColorStop(1,'#7dd1b004');ctx.fillStyle=g;ctx.fill();}
    ctx.beginPath();ctx.arc(X(count),Y(pts[count]),4,0,Math.PI*2);ctx.fillStyle='#d5f2d2';ctx.fill();
    score.textContent=pts[count].toFixed(3);vector.textContent='Vector '+(count+1)+' / '+pts.length;
  }
  const media=matchMedia('(prefers-reduced-motion: reduce)');let start=null,raf=0;
  function frame(t){if(start===null)start=t;const count=Math.min(pts.length-1,Math.floor((t-start)/72));draw(count);if(count<pts.length-1&&!media.matches)raf=requestAnimationFrame(frame);}
  if(media.matches)draw(pts.length-1);else raf=requestAnimationFrame(frame);
  media.addEventListener('change',()=>{cancelAnimationFrame(raf);draw(pts.length-1);});
  // Replay a real trace when entering the model card again; no fabricated indicators.
  canvas.parentElement.parentElement.addEventListener('pointerenter',()=>{if(!media.matches){cancelAnimationFrame(raf);start=null;raf=requestAnimationFrame(frame);}});
})();
