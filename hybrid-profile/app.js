"use strict";
const sourceProjects=[
 {id:"barns",name:"Barn’s",subtitle:"Instant Saudi coffee",category:"TVC",cover:"barns-3",gallery:["barns-1","barns-2","barns-3","barns-4"],credits:[["Client","Barn’s"],["Agency","UBRAND"],["Production","Argon Production · HYBRID"]],details:[["Product","Instant Saudi coffee."],["Concept","People often get served coffee that tastes a little off — too sour, too weak, or simply unsatisfying. In one family, a son has found the perfect recipe, and now it’s about to be shared with the world."],["Challenge","Budget overruns nearly led to cancellation. The team worked hard to reduce costs while maintaining the creative vision."]],notice:"The original company profile identifies this project as not yet published."},
 {id:"easy-bites",name:"Easy Bites",subtitle:"HoReCa Riyadh 2024 · Product launch",category:"Animation",cover:"easy-1",gallery:["easy-1","easy-2","easy-3","easy-4"],metric:["20h","before exhibition opening"],credits:[["Client","Future Harvest · Easy Bites"],["Agency / Production","HYBRID"]],details:[["Brief","Create LED screen animation for a new product launch at HoReCa 2024."],["Challenge","The deadline was only 20 hours before the exhibition opened."],["Solution","Develop a minimalist visual style and maintain consistent motion principles across the entire video."]]},
 {id:"philips",name:"Philips",subtitle:"Riyadh · New product launch",category:"Video production",cover:"philips-1",gallery:["philips-1"],fit:"contain",credits:[["Client","Philips"],["Agency","Haut"],["Production","HYBRID"]],details:[["Brief","Film Riyadh’s most iconic locations for further animation work, supporting a new product launch in Saudi Arabia."],["Decision","Capture the city from various angles so that Riyadh is recognizable on social media."]],links:[["Watch original project","https://drive.google.com/file/d/1nEm-vsGX2xEQMcN2Uv-oCa8VruZZeQzx/preview"]]},
 {id:"restore",name:"re:Store",subtitle:"Reflections · Multi-brand campaign",category:"TVC",cover:"restore-1",gallery:["restore-1"],metric:["15+","brands featured"],credits:[["Client","re:Store"],["Agency / Production","HYBRID"]],details:[["Brief","Showcase over 15 brands in a way that resonates with a younger generation."],["Challenge","Significant differences in the sizes of products."],["Solution","A visual concept based on mirror reflections, multiplying products to draw more attention to each one."]],links:[["Watch original film","https://www.youtube.com/watch?v=Xex5t61gGMI"]]},
 {id:"imaa",name:"IMAA",subtitle:"Sale campaign · Photography",category:"Photography",cover:"imaa-1",gallery:["imaa-1","imaa-2"],metric:["30","retouched photos"],credits:[["Client","IMAA"],["Agency / Production","HYBRID"]],details:[["Brief","Create content for an upcoming sale campaign."],["Result","30 retouched photographs for the launch promotion."]],links:[["Visit brand page","https://www.instagram.com/imaaperfumes/"]]},
 {id:"white-case",name:"White & Case",subtitle:"Corporate family event",category:"Event coverage",cover:"event-5",gallery:Array.from({length:12},(_,i)=>"event-"+(i+1)),credits:[["Client","White & Case"],["Agency","Capital Entertainment"],["Production","HYBRID"]],details:[["Brief","Capture activities and emotions at a corporate event for employees and their families."],["Challenge","Large-area coverage with multiple activity zones operating at the same time."],["Solution","Use walkie-talkies to coordinate crews and add an extra manager to oversee timing and ensure significant moments are not missed."]],links:[["Watch event film","https://drive.google.com/file/d/1tQ4fBUjWcjMIdWq5dmjcxHsMQqCdt8Ab/preview"]]},
 {id:"jarir",name:"Jarir Bookstore",subtitle:"National Day 2023",category:"Cinematography",cover:"jarir-1",gallery:Array.from({length:6},(_,i)=>"jarir-"+(i+1)),metric:["5.6M","views on X · reported in profile"],credits:[["Client","Jarir Bookstore"],["Agency","Eighties Creative"],["Production","Boosha Production"],["Cinematography","Anna Vlasova"]],details:[["Task","Highlight the main character — the book."],["Solution","Use dynamic lighting techniques for seamless transitions that draw the audience’s attention."]],links:[["Watch original film","https://youtu.be/KHAmrt_RnmM"]]},
 {id:"raqam",name:"Raqamyah",subtitle:"Raqamia App · Comedy campaign",category:"Cinematography",cover:"raqam-5",gallery:Array.from({length:7},(_,i)=>"raqam-"+(i+1)),metric:["10.9M","views on X · reported in profile"],credits:[["Client","Raqamyah"],["Agency","Dice"],["Production","Wattan Frames"],["Cinematography","Anna Vlasova"]],details:[["Task","Implement the comedy concept from Dice Agency."],["Solution","Lead scenes with high-key lighting to establish the right mood. Dynamic editing and vibrant colour grading elevate the script and capture the audience’s attention."]],links:[["Watch on X","https://x.com/raqamyah/status/1748009059209335024"]]}
];
// Lead with Anaa’s credited cinematography, then the studio’s original projects.
const projects=[...sourceProjects.filter(p=>p.category==="Cinematography"),...sourceProjects.filter(p=>p.category!=="Cinematography")];
const ownership=p=>p.category==="Cinematography"?"Anaa Dop":"HYBRID Studio";
const $=id=>document.getElementById(id);
const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e};
const path=n=>"assets/"+n+".webp";
const reduced=window.matchMedia("(prefers-reduced-motion: reduce)");
let filter="All",featured=0,current=0,galleryIndex=0,returnFocus=null,presenting=false;
const dialog=$("case-dialog"),projectGrid=$("projects");
const visibleProjects=()=>projects.map((p,i)=>({p,i})).filter(x=>filter==="All"||(filter==="DOP"&&x.p.category==="Cinematography")||(filter==="Studio"&&x.p.category!=="Cinematography")||filter===x.p.category);
function renderFeature(index,scrollToCard=false){
 const p=projects[index];featured=index;const image=$("feature-image");image.src=path(p.cover);image.alt=p.name+" project still";image.style.objectFit=p.fit||"cover";
 $("open-featured").setAttribute("aria-label","Open "+p.name+" case study");
 $("feature-category").textContent=ownership(p)+" · "+p.category;$("feature-title").textContent=p.name;$("feature-subtitle").textContent=p.subtitle;
 $("feature-metric").textContent=p.metric?p.metric.join(" · "):"";
 const visible=visibleProjects(),pos=visible.findIndex(x=>x.i===index);
 $("feature-count").textContent=String(pos+1).padStart(2,"0")+" / "+String(visible.length).padStart(2,"0");
 $("feature-prev").disabled=visible.length<2;$("feature-next").disabled=visible.length<2;
 [...projectGrid.children].forEach(b=>{const active=b.dataset.project===p.id;b.setAttribute("aria-pressed",String(active));
 if(active&&scrollToCard){const r=b.getBoundingClientRect(),c=projectGrid.getBoundingClientRect();if(r.left<c.left||r.right>c.right)projectGrid.scrollTo({left:Math.max(0,b.offsetLeft-projectGrid.firstElementChild.offsetLeft-15),behavior:reduced.matches?"instant":"smooth"})}});
 if(!reduced.matches&&image.animate)image.animate([{opacity:.35,transform:"scale(1.025)"},{opacity:1,transform:"scale(1)"}],{duration:460,easing:"cubic-bezier(.2,.7,.2,1)"});
}
function renderProjects(){
 projectGrid.replaceChildren();
 const visible=visibleProjects();
 visible.forEach(({p,i})=>{
   const b=el("button","project-card");b.type="button";b.dataset.project=p.id;b.setAttribute("aria-label","Select "+p.name+" — "+p.category);b.setAttribute("aria-pressed","false");
   const media=el("div","project-media"),im=el("img");im.src=path(p.cover);im.alt="";im.loading="lazy";im.decoding="async";if(p.fit)im.style.objectFit=p.fit;
   media.append(im);b.append(media,el("div","project-caption",p.name),el("div","project-owner",ownership(p)));b.addEventListener("click",()=>renderFeature(i));projectGrid.append(b);
 });
 if(visible.length)renderFeature(visible.some(x=>x.i===featured)?featured:visible[0].i);
}
function setFilter(value){filter=value;document.querySelectorAll(".filter").forEach(b=>{const active=b.dataset.filter===value;b.classList.toggle("active",active);b.setAttribute("aria-pressed",String(active))});renderProjects();}
document.querySelectorAll(".filter").forEach(b=>b.addEventListener("click",()=>setFilter(b.dataset.filter)));
function stepFeature(delta){const vis=visibleProjects(),pos=vis.findIndex(x=>x.i===featured);if(vis.length)renderFeature(vis[(pos+delta+vis.length)%vis.length].i,true)}
$("feature-prev").addEventListener("click",()=>stepFeature(-1));$("feature-next").addEventListener("click",()=>stepFeature(1));$("open-featured").addEventListener("click",()=>openProject(featured,false));$("view-featured").addEventListener("click",()=>openProject(featured,false));
projectGrid.addEventListener("keydown",e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft"){e.preventDefault();stepFeature(e.key==="ArrowRight"?1:-1);const b=projectGrid.querySelector('[aria-pressed="true"]');b?.focus({preventScroll:true})}});
let touchStart=null;
$("feature").addEventListener("touchstart",e=>{touchStart=e.touches[0].clientX},{passive:true});
$("feature").addEventListener("touchend",e=>{if(touchStart===null)return;const dx=e.changedTouches[0].clientX-touchStart;touchStart=null;if(Math.abs(dx)>65)stepFeature(dx<0?1:-1)},{passive:true});
function renderGallery(){
 const p=projects[current], image=$("case-image");image.src=path(p.gallery[galleryIndex]);image.alt=p.name+" — project still "+(galleryIndex+1);
 $("gallery-count").textContent=(galleryIndex+1)+" / "+p.gallery.length;
 $("prev-image").hidden=$("next-image").hidden=p.gallery.length<2;
 [...$("thumbs").children].forEach((b,i)=>b.setAttribute("aria-pressed",String(i===galleryIndex)));
 const active=$("thumbs").children[galleryIndex];if(active&&active.getBoundingClientRect().right>$("thumbs").getBoundingClientRect().right)active.scrollIntoView({block:"nearest",inline:"nearest",behavior:"smooth"});
}
function showGallery(i){const l=projects[current].gallery.length;galleryIndex=(i+l)%l;renderGallery();}
function setProject(i){
 current=i;galleryIndex=0;const p=projects[i];
 $("case-count").textContent=(presenting?"Portfolio presentation":"Project details")+" · "+(i+1)+" of "+projects.length;
 $("case-category").textContent=ownership(p)+" · "+p.category;$("case-title").textContent=p.name;$("case-subtitle").textContent=p.subtitle;
 const metric=$("case-metric");metric.replaceChildren();if(p.metric){const panel=el("div","metric-panel");panel.append(el("strong",null,p.metric[0]),el("span",null,p.metric[1]));metric.append(panel);}
 const credit=$("case-credits");credit.replaceChildren();p.credits.forEach(([k,v])=>{const d=el("div");d.append(el("small",null,k),el("strong",null,v));credit.append(d)});
 const details=$("case-details");details.replaceChildren();p.details.forEach(([h,t])=>{const d=el("div","case-detail");d.append(el("h3",null,h),el("p",null,t));details.append(d)});if(p.notice)details.append(el("p","notice",p.notice));
 const links=$("case-links");links.replaceChildren();(p.links||[]).forEach(([label,url])=>{const a=el("a","button primary compact",label+" ↗");a.href=url;a.target="_blank";a.rel="noopener noreferrer";links.append(a)});
 const share=el("button","button outline compact","Copy project link");share.addEventListener("click",async()=>{const link=new URL(location.href);link.hash="project="+p.id;try{await navigator.clipboard.writeText(link.href);share.textContent="Link copied";setTimeout(()=>share.textContent="Copy project link",1800)}catch{prompt("Copy this project link:",link.href)}});links.append(share);
 const thumbs=$("thumbs");thumbs.replaceChildren();p.gallery.forEach((n,j)=>{const b=el("button");b.type="button";b.setAttribute("aria-label","View still "+(j+1));b.setAttribute("aria-pressed",String(j===0));const im=el("img");im.src=path(n);im.alt="";im.loading="lazy";b.append(im);b.addEventListener("click",()=>showGallery(j));thumbs.append(b)});renderGallery();
 for(const id of ["prev-case","prev-case2"])$(id).disabled=i===0;for(const id of ["next-case","next-case2"])$(id).disabled=i===projects.length-1;
 if(dialog.open)dialog.scrollTop=0;
 history.replaceState(null,"","#project="+p.id);
}
function openProject(i,mode=false){if(!dialog.open){returnFocus=document.activeElement;presenting=mode;dialog.showModal();document.body.style.overflow="hidden"}setProject(i);$("close").focus({preventScroll:true});}
function closeProject(){if(dialog.open)dialog.close();}
dialog.addEventListener("close",()=>{document.body.style.overflow="";history.replaceState(null,"","#work");if(returnFocus instanceof HTMLElement)returnFocus.focus({preventScroll:true});});
dialog.addEventListener("cancel",e=>{e.preventDefault();closeProject()});
dialog.addEventListener("click",e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeProject()}});
$("close").addEventListener("click",closeProject);
$("prev-image").addEventListener("click",()=>showGallery(galleryIndex-1));$("next-image").addEventListener("click",()=>showGallery(galleryIndex+1));
["prev-case","prev-case2"].forEach(id=>$(id).addEventListener("click",()=>{if(current>0)setProject(current-1)}));
["next-case","next-case2"].forEach(id=>$(id).addEventListener("click",()=>{if(current<projects.length-1)setProject(current+1)}));
["present","present2"].forEach(id=>$(id).addEventListener("click",()=>openProject(0,true)));
document.addEventListener("keydown",e=>{if(!dialog.open)return;if(e.key==="ArrowLeft"){e.preventDefault();if(presenting&&!e.shiftKey){if(current>0)setProject(current-1)}else showGallery(galleryIndex-1)}if(e.key==="ArrowRight"){e.preventDefault();if(presenting&&!e.shiftKey){if(current<projects.length-1)setProject(current+1)}else showGallery(galleryIndex+1)}});
// The opening lens uses original artwork; the ring, glass and optical motion are built locally.
const optics=document.querySelector(".optics"),lens=$("lens-position");
const lensProjects=projects.map((_,i)=>i);let lensIndex=0;
function showLens(i){lensIndex=(i+lensProjects.length)%lensProjects.length;const p=projects[lensProjects[lensIndex]],im=$("lens-image");im.src=path(p.cover);im.alt=p.name+" campaign";$("lens-title").textContent=p.name;$("lens-credit").textContent=ownership(p)+" · "+p.category;if(!reduced.matches&&im.animate)im.animate([{opacity:.18},{opacity:1}],{duration:420,easing:"ease-out"})}
$("lens-prev").addEventListener("click",()=>showLens(lensIndex-1));$("lens-next").addEventListener("click",()=>showLens(lensIndex+1));
function resetLens(){lens.style.removeProperty("--tilt-x");lens.style.removeProperty("--tilt-y")}
optics.addEventListener("pointermove",e=>{if(e.pointerType!=="mouse"||reduced.matches)return;const r=optics.getBoundingClientRect(),x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;lens.style.setProperty("--tilt-x",(4-y*16)+"deg");lens.style.setProperty("--tilt-y",(-10+x*22)+"deg")});
optics.addEventListener("pointerleave",resetLens);
// Scroll-driven story. The buttons also work without scroll or motion.
const story=$("story"),storyImages=[...document.querySelectorAll(".story-image")],storyText=[...document.querySelectorAll(".story-text")],storyTabs=[...document.querySelectorAll(".story-tabs button")],storyBars=[...document.querySelectorAll(".story-progress span")];let stage=-1;
function setStage(i){if(i===stage)return;stage=i;storyImages.forEach((im,j)=>im.classList.toggle("active",i===j));storyText.forEach((t,j)=>{t.classList.toggle("active",i===j);t.setAttribute("aria-hidden",String(i!==j))});storyTabs.forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));storyBars.forEach((b,j)=>{b.classList.toggle("active",i===j);b.classList.toggle("complete",j<i)});$("story-number").textContent=String(i+1).padStart(2,"0")+" / 03";}
setStage(0);
function getStoryGeometry(){const r=story.getBoundingClientRect(),sticky=story.querySelector(".story-sticky"),top=Number.parseFloat(getComputedStyle(sticky).top)||0;return {r,top,travel:Math.max(1,r.height-sticky.offsetHeight)}}
storyTabs.forEach((b,i)=>b.addEventListener("click",()=>{setStage(i);if(reduced.matches)return;const {r,top,travel}=getStoryGeometry();window.scrollTo({top:window.scrollY+r.top-top+travel*((i+.42)/3),behavior:"smooth"})}));
let scheduled=false;function updateScroll(){scheduled=false;const max=document.documentElement.scrollHeight-innerHeight,progress=max>0?scrollY/max:0;document.documentElement.style.setProperty("--progress",Math.max(0,Math.min(1,progress)));if(!reduced.matches){const {r,top,travel}=getStoryGeometry(),p=Math.max(0,Math.min(.999,(top-r.top)/travel));if(r.top<=top+8&&r.bottom>top)setStage(Math.min(2,Math.floor(p*3)));}}
function schedule(){if(!scheduled){scheduled=true;requestAnimationFrame(updateScroll)}}
window.addEventListener("scroll",schedule,{passive:true});window.addEventListener("resize",schedule,{passive:true});reduced.addEventListener?.("change",schedule);
// Service image follows the open native accordion.
const services=[["restore-1","Creative concept project"],["event-5","Video production on location"],["imaa-1","Photographic campaign"],["jarir-1","Cinematography project"]];
const serviceDetails=[...document.querySelectorAll(".service-list details")];
serviceDetails.forEach((detail,i)=>detail.addEventListener("toggle",()=>{if(!detail.open)return;serviceDetails.forEach(other=>{if(other!==detail&&other.open)other.open=false});const [n,alt]=services[i];$("service-image").src=path(n);$("service-image").alt=alt;if(!reduced.matches&&$("service-image").animate)$("service-image").animate([{opacity:.25},{opacity:1}],{duration:400})}));
// Full-screen menu with focus and Escape support.
const menu=$("menu"),nav=$("nav"),navClose=$("nav-close");
function openMenu(){if(dialog.open)return;nav.showModal();document.body.style.overflow="hidden";menu.setAttribute("aria-expanded","true");$("menu-label").textContent="Close";navClose.focus()}
function closeMenu(){if(nav.open)nav.close()}
menu.addEventListener("click",()=>nav.open?closeMenu():openMenu());navClose.addEventListener("click",closeMenu);
nav.addEventListener("close",()=>{document.body.style.overflow="";menu.setAttribute("aria-expanded","false");$("menu-label").textContent="Menu";menu.focus({preventScroll:true})});
nav.addEventListener("cancel",e=>{e.preventDefault();closeMenu()});
const navPreviews=["restore-1","jarir-1","barns-3","imaa-1","event-5","raqam-5"];
nav.querySelectorAll("nav a").forEach((a,i)=>{const show=()=>{$("nav-image").src=path(navPreviews[i]);if(!reduced.matches&&$("nav-image").animate)$("nav-image").animate([{opacity:.25},{opacity:.72}],{duration:380})};a.addEventListener("mouseenter",show);a.addEventListener("focus",show);a.addEventListener("click",()=>{closeMenu();document.body.style.overflow=""})});
renderProjects();
function deepLink(){const id=location.hash.startsWith("#project=")?location.hash.slice(9):"";const i=projects.findIndex(p=>p.id===id);if(i>=0){$("work").scrollIntoView({behavior:"instant"});openProject(i,false)}}
window.addEventListener("hashchange",deepLink);deepLink();
document.documentElement.classList.add("motion-ready");
if(!reduced.matches&&"IntersectionObserver" in window){const io=new IntersectionObserver(entries=>entries.forEach(x=>{if(x.isIntersecting){x.target.classList.add("visible");io.unobserve(x.target)}}),{threshold:.12});document.querySelectorAll(".reveal").forEach(x=>io.observe(x))}else document.querySelectorAll(".reveal").forEach(x=>x.classList.add("visible"));
schedule();
