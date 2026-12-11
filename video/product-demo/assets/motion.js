const filmTimeline = gsap.timeline({paused:true});
const byName = Object.fromEntries(FILM.shots.map(shot => [shot.name,shot]));
for (const shot of FILM.shots) {
  const scope=document.getElementById(shot.name);
  const entering = scope.querySelectorAll('.eyebrow,h1,h2,.copy>p,.resultbody h3');
  filmTimeline.from(entering,{y:38,opacity:0,duration:.62,stagger:.11,ease:'power3.out'},shot.start+.1);
}
function enter(selector,vars,at) { filmTimeline.from(selector,vars,at); }
enter('.file',{rotationY:-23,x:90,y:16,opacity:0,duration:.66,stagger:1.1,ease:'power3.out'},6.5);
enter('.codepanel',{x:85,opacity:0,duration:.75,ease:'power3.out'},13.57);
enter('.codepanel pre',{clipPath:'inset(0 0 100% 0)',duration:1.8,ease:'power2.inOut'},13.88);
enter('.statuses span',{y:8,opacity:0,duration:.28,stagger:.55,ease:'power2.out'},17.18);
enter('.runfact',{x:-23,opacity:0,duration:.45,ease:'power2.out'},26.1);
enter('.metric',{y:22,opacity:0,duration:.65,ease:'power2.out'},31.20);
enter('.archive',{x:100,rotation:2,opacity:0,duration:.7,ease:'power3.out'},39.53);
for (const [i,at] of [40.42,43.12,46.15].entries())
  enter(document.querySelectorAll('.record')[i],{x:28,opacity:0,duration:.5,ease:'power2.out'},at);
enter('.total',{y:50,opacity:0,duration:.65,ease:'power3.out'},51.94);
enter('.breakdown span',{y:12,opacity:0,stagger:.16,duration:.4},53.21);
enter('.endbrand',{y:18,opacity:0,duration:.5},54.78);
for(const name of ['opening','coverage']) {
  const shot=byName[name], clock={t:0}, draw=name==='opening'?drawGrammar:drawCity;
  filmTimeline.to(clock,{t:shot.length,duration:shot.length,ease:'none',onUpdate:()=>draw(clock.t)},shot.start);
}
for(const shot of FILM.shots.slice(1)) {
  const cut=shot.start;
  filmTimeline.fromTo('.transition',{scaleX:0,transformOrigin:'left center'},{scaleX:1,duration:.19,ease:'power3.in',immediateRender:false},cut-.19);
  filmTimeline.to('.transition',{scaleX:0,transformOrigin:'right center',duration:.26,ease:'power3.out'},cut);
}
window.__timelines = window.__timelines || {};
window.__timelines["grammaforge"] = filmTimeline;

