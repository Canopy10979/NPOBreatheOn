(function(){
'use strict';
const menu = document.getElementById('menu');
const nav = document.getElementById('navigation');
if (menu && nav) {
  const close = () => { menu.setAttribute('aria-expanded','false'); nav.classList.remove('open'); };
  menu.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') !== 'true';
    menu.setAttribute('aria-expanded', String(open)); nav.classList.toggle('open',open);
  });
  nav.addEventListener('click', e => { if (e.target.closest('a')) close(); });
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){close();menu.focus();}});
  matchMedia('(min-width: 921px)').addEventListener('change',close);
}
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
if ('IntersectionObserver' in window && !reduced.matches) {
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) if (entry.isIntersecting) {
      entry.target.classList.add('visible'); observer.unobserve(entry.target);
    }
  }, {threshold:0.08});
  document.querySelectorAll('.reveal').forEach(el => {
    if (el.getBoundingClientRect().top > innerHeight * .94 && el.offsetHeight < innerHeight * 3) {
      el.classList.add('ready'); observer.observe(el);
    }
  });
}
const carousel = document.getElementById('stories-carousel');
if (carousel) {
  const slides = [...carousel.querySelectorAll('[data-story]')];
  const dots = [...carousel.querySelectorAll('[data-dot]')];
  const counter = document.getElementById('story-count');
  const play = document.getElementById('story-play');
  let index=0, timer=null;
  const show = n => {
    index=(n+slides.length)%slides.length;
    slides.forEach((slide,i)=>slide.hidden=i!==index);
    dots.forEach((dot,i)=>{if(i===index)dot.setAttribute('aria-current','true');else dot.removeAttribute('aria-current');});
    counter.textContent=(index+1)+' / '+slides.length;
  };
  const stop = () => { if(timer!==null)clearInterval(timer);timer=null;play.textContent='Play';play.setAttribute('aria-pressed','false');play.setAttribute('aria-label','Start automatic slideshow');counter.setAttribute('aria-live','polite'); };
  const next = n => {stop();show(n);};
  document.getElementById('story-prev').addEventListener('click',()=>next(index-1));
  document.getElementById('story-next').addEventListener('click',()=>next(index+1));
  dots.forEach((dot,i)=>dot.addEventListener('click',()=>next(i)));
  play.addEventListener('click',()=>{
    if(timer!==null){stop();return;}
    timer=setInterval(()=>show(index+1),7500);play.textContent='Pause';play.setAttribute('aria-pressed','true');play.setAttribute('aria-label','Pause automatic slideshow');counter.setAttribute('aria-live','off');
  });
  carousel.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'){e.preventDefault();next(index-1);}if(e.key==='ArrowRight'){e.preventDefault();next(index+1);}});
  carousel.addEventListener('focusin',e=>{if(e.target!==play)stop();});
  carousel.addEventListener('mouseenter',stop);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
  reduced.addEventListener('change',()=>{if(reduced.matches)stop();});
}

// Subtle scroll-linked motion, limited to the reading progress and photograph framing.
let scrollQueued=false;
const workPhoto=document.querySelector('.work-photo');
function paintScroll(){
  scrollQueued=false;
  const total=Math.max(1,document.documentElement.scrollHeight-innerHeight);
  document.documentElement.style.setProperty('--reading-progress',Math.min(100,Math.max(0,scrollY/total*100))+'%');
  if(workPhoto&&!reduced.matches){
    const r=workPhoto.getBoundingClientRect();
    if(r.bottom>0&&r.top<innerHeight){
      const v=Math.max(0,Math.min(1,(innerHeight-r.top)/(innerHeight+r.height)));
      workPhoto.style.setProperty('--photo-position',(38+v*15)+'%');
    }
  }
}
function queueScroll(){if(!scrollQueued){scrollQueued=true;requestAnimationFrame(paintScroll);}}
window.addEventListener('scroll',queueScroll,{passive:true});
window.addEventListener('resize',queueScroll);
queueScroll();

})();
