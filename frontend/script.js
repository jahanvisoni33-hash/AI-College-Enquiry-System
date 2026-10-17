const menuButton=document.querySelector('.menu-toggle');const nav=document.querySelector('.nav-wrap nav');if(menuButton&&nav){menuButton.addEventListener('click',()=>nav.classList.toggle('open'));nav.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>nav.classList.remove('open')))}
const observer=new IntersectionObserver(entries=>entries.forEach(entry=>{if(entry.isIntersecting){entry.target.classList.add('visible');observer.unobserve(entry.target)}}),{threshold:.14});document.querySelectorAll('.intro-grid,.stats,.section-head,.program-card,.tour-copy,.tour-visual,.person,.contact-card').forEach(el=>{el.classList.add('reveal');observer.observe(el)});
document.querySelectorAll('a.page-link').forEach(link=>link.addEventListener('click',event=>{if(event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;event.preventDefault();document.body.classList.add('page-leaving');window.setTimeout(()=>window.location.href=link.href,220)}));

// Reveal each main section as the visitor scrolls, with a restrained 3D lift.
const stages=[...document.querySelectorAll('main > section:not(.hero)')];
const stageObserver=new IntersectionObserver(entries=>entries.forEach(entry=>{if(entry.isIntersecting){entry.target.classList.add('stage-visible');stageObserver.unobserve(entry.target)}}),{threshold:.08,rootMargin:'0px 0px -7% 0px'});
stages.forEach(section=>{section.classList.add('scroll-stage');stageObserver.observe(section)});
const navLinks=[...document.querySelectorAll('.nav-wrap nav a[href^="#"]')];
const navObserver=new IntersectionObserver(entries=>entries.forEach(entry=>{if(entry.isIntersecting){navLinks.forEach(link=>link.classList.toggle('active',link.hash===`#${entry.target.id}`))}}),{rootMargin:'-35% 0px -55% 0px'});
document.querySelectorAll('main section[id]').forEach(section=>navObserver.observe(section));
// Scroll-driven depth: section planes tilt gently as they travel through the viewport.
const reducedMotion=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const heroArt=document.querySelector('.hero-art.forest-hero');
const tourVisual=document.querySelector('.tour-visual');
let scrollFrame=0;
function updateScrollDepth(){
 scrollFrame=0;
 const viewportHeight=window.innerHeight||1;
 const progress=Math.max(0,Math.min(1,window.scrollY/(document.documentElement.scrollHeight-viewportHeight||1)));
 const heroSection=document.querySelector('.home-page .forest-hero-section');
 if(heroSection){const heroRect=heroSection.getBoundingClientRect();const heroProgress=Math.max(0,Math.min(1,(viewportHeight-heroRect.bottom)/(heroRect.height*.75||1)));document.documentElement.style.setProperty('--hero-scroll',heroProgress.toFixed(3));}
 document.documentElement.style.setProperty('--scroll-progress',`${progress*100}%`);
 if(reducedMotion)return;
 for(const section of stages){
  const rect=section.getBoundingClientRect();
  const center=rect.top+rect.height/2;
  const distance=Math.max(-1,Math.min(1,(center-viewportHeight*.5)/(viewportHeight*.82)));
  const depth=Math.abs(distance);
  section.style.setProperty('--scroll-tilt',`${distance*6}deg`);
  section.style.setProperty('--scroll-lift',`${depth*24}px`);
  section.style.setProperty('--scroll-scale',`${1-depth*.025}`);
 }
 for(const visual of [heroArt,tourVisual])if(visual){
  const rect=visual.getBoundingClientRect();
  const center=rect.top+rect.height/2;
  const shift=Math.max(-22,Math.min(22,(viewportHeight*.5-center)*.045));
  visual.style.setProperty('--scroll-parallax',`${shift}px`);
 }
}
function requestScrollDepth(){if(!scrollFrame)scrollFrame=requestAnimationFrame(updateScrollDepth)}
window.addEventListener('scroll',requestScrollDepth,{passive:true});
window.addEventListener('resize',requestScrollDepth,{passive:true});
updateScrollDepth();

// Let the university seal greet the visitor, then glide into its permanent hero position.
const homeOpening=document.querySelector('.home-opening');
const openingLogo=homeOpening?.querySelector('.home-opening-logo');
const openingBackdrop=homeOpening?.querySelector('.home-opening-backdrop');
const destinationLogo=document.querySelector('.forest-mark');
const prefersReducedMotion=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
if(homeOpening&&openingLogo&&openingBackdrop&&destinationLogo){
 document.body.classList.add('home-intro-running');
 const finishOpening=(showCopyMotion=true)=>{
  document.body.classList.remove('home-intro-running');
  document.body.classList.add('home-intro-complete');
  if(showCopyMotion)document.body.classList.add('home-copy-entering');
  homeOpening.remove();
  const heroCopy=document.querySelector('.hero-copy');
  if(showCopyMotion)heroCopy?.addEventListener('animationend',()=>document.body.classList.remove('home-copy-entering'),{once:true});
 };
 if(prefersReducedMotion){finishOpening(false);}
 else{
  window.setTimeout(()=>{
   const from=openingLogo.getBoundingClientRect();
   const to=destinationLogo.getBoundingClientRect();
   openingLogo.style.left=`${from.left}px`;
   openingLogo.style.top=`${from.top}px`;
   openingLogo.style.width=`${from.width}px`;
   openingLogo.style.height=`${from.height}px`;
   openingLogo.style.transform='none';
   const move=openingLogo.animate([
    {transform:'translate(0,0) scale(1,1)'},
    {transform:`translate(${to.left-from.left}px,${to.top-from.top}px) scale(${to.width/from.width},${to.height/from.height})`}
   ],{duration:1350,easing:'cubic-bezier(.68,0,.22,1)',fill:'forwards'});
   openingBackdrop.animate([{opacity:1},{opacity:0}],{duration:1050,delay:260,easing:'ease-in-out',fill:'forwards'});
   window.setTimeout(()=>document.body.classList.add('home-copy-entering'),510);
   move.finished.then(finishOpening);
  },420);
 }
}
