"use strict";
const projects=[
 {id:"barns",name:"Barn’s",subtitle:"Instant Saudi coffee",category:"TVC",cover:"barns-3",gallery:["barns-1","barns-2","barns-3","barns-4"],credits:[["Client","Barn’s"],["Agency","UBRAND"],["Production","Argon Production · HYBRID"]],details:[["Product","Instant Saudi coffee."],["Concept","People often get served coffee that tastes a little off — too sour, too weak, or simply unsatisfying. In one family, a son has found the perfect recipe, and now it’s about to be shared with the world."],["Challenge","Budget overruns nearly led to cancellation. The team worked hard to reduce costs while maintaining the creative vision."]],notice:"The original company profile identifies this project as not yet published."},
 {id:"easy-bites",name:"Easy Bites",subtitle:"HoReCa Riyadh 2024 · Product launch",category:"Animation",cover:"easy-1",gallery:["easy-1","easy-2","easy-3","easy-4"],metric:["20h","before exhibition opening"],credits:[["Client","Future Harvest · Easy Bites"],["Agency / Production","HYBRID"]],details:[["Brief","Create LED screen animation for a new product launch at HoReCa 2024."],["Challenge","The deadline was only 20 hours before the exhibition opened."],["Solution","Develop a minimalist visual style and maintain consistent motion principles across the entire video."]]},
 {id:"philips",name:"Philips",subtitle:"Riyadh · New product launch",category:"Video production",cover:"philips-1",gallery:["philips-1"],fit:"contain",credits:[["Client","Philips"],["Agency","Haut"],["Production","HYBRID"]],details:[["Brief","Film Riyadh’s most iconic locations for further animation work, supporting a new product launch in Saudi Arabia."],["Decision","Capture the city from various angles so that Riyadh is recognizable on social media."]],links:[["Watch original project","https://drive.google.com/file/d/1nEm-vsGX2xEQMcN2Uv-oCa8VruZZeQzx/preview"]]},
 {id:"restore",name:"re:Store",subtitle:"Reflections · Multi-brand campaign",category:"TVC",cover:"restore-1",gallery:["restore-1"],metric:["15+","brands featured"],credits:[["Client","re:Store"],["Agency / Production","HYBRID"]],details:[["Brief","Showcase over 15 brands in a way that resonates with a younger generation."],["Challenge","Significant differences in the sizes of products."],["Solution","A visual concept based on mirror reflections, multiplying products to draw more attention to each one."]],links:[["Watch original film","https://www.youtube.com/watch?v=Xex5t61gGMI"]]},
 {id:"imaa",name:"IMAA",subtitle:"Sale campaign · Photography",category:"Photography",cover:"imaa-1",gallery:["imaa-1","imaa-2"],metric:["30","retouched photos"],credits:[["Client","IMAA"],["Agency / Production","HYBRID"]],details:[["Brief","Create content for an upcoming sale campaign."],["Result","30 retouched photographs for the launch promotion."]],links:[["Visit brand page","https://www.instagram.com/imaaperfumes/"]]},
 {id:"white-case",name:"White & Case",subtitle:"Corporate family event",category:"Event coverage",cover:"event-5",gallery:Array.from({length:12},(_,i)=>"event-"+(i+1)),credits:[["Client","White & Case"],["Agency","Capital Entertainment"],["Production","HYBRID"]],details:[["Brief","Capture activities and emotions at a corporate event for employees and their families."],["Challenge","Large-area coverage with multiple activity zones operating at the same time."],["Solution","Use walkie-talkies to coordinate crews and add an extra manager to oversee timing and ensure significant moments are not missed."]],links:[["Watch event film","https://drive.google.com/file/d/1tQ4fBUjWcjMIdWq5dmjcxHsMQqCdt8Ab/preview"]]},
 {id:"jarir",name:"Jarir Bookstore",subtitle:"National Day 2023",category:"Cinematography",cover:"jarir-1",gallery:Array.from({length:6},(_,i)=>"jarir-"+(i+1)),metric:["5.6M","views on X · reported in profile"],credits:[["Client","Jarir Bookstore"],["Agency","Eighties Creative"],["Production","Boosha Production"],["Cinematography","Anna Vlasova"]],details:[["Task","Highlight the main character — the book."],["Solution","Use dynamic lighting techniques for seamless transitions that draw the audience’s attention."]],links:[["Watch original film","https://youtu.be/KHAmrt_RnmM"]]},
 {id:"raqam",name:"Raqamyah",subtitle:"Raqamia App · Comedy campaign",category:"Cinematography",cover:"raqam-5",gallery:Array.from({length:7},(_,i)=>"raqam-"+(i+1)),metric:["10.9M","views on X · reported in profile"],credits:[["Client","Raqamyah"],["Agency","Dice"],["Production","Wattan Frames"],["Cinematography","Anna Vlasova"]],details:[["Task","Implement the comedy concept from Dice Agency."],["Solution","Lead scenes with high-key lighting to establish the right mood. Dynamic editing and vibrant colour grading elevate the script and capture the audience’s attention."]],links:[["Watch on X","https://x.com/raqamyah/status/1748009059209335024"]]}
];
const $=id=>document.getElementById(id);
const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e};
const path=n=>"assets/"+n+".webp";
let filter="All",current=0,galleryIndex=0,returnFocus=null,presenting=false;
const dialog=$("case-dialog"), projectGrid=$("projects");
function renderProjects(){
  projectGrid.replaceChildren();
  projects.filter(p=>filter==="All"||filter===p.category).forEach(p=>{
    const idx=projects.indexOf(p), b=el("button","project-card");b.type="button";b.dataset.project=p.id;b.setAttribute("aria-label","Explore "+p.name+" — "+p.category);
    const media=el("div","project-media"), img=el("img");img.src=path(p.cover);img.alt=p.name+" project still";img.loading="lazy";img.decoding="async";if(p.fit)img.style.objectFit=p.fit;media.append(img,el("span","project-tag",p.category));if(p.metric)media.append(el("span","project-metric",p.metric.join(" · ")));
    const caption=el("div","project-caption"), text=el("div");text.append(el("h3",null,p.name),el("p",null,p.subtitle));caption.append(text,el("span","project-arrow","↗"));b.append(media,caption);
    b.addEventListener("click",()=>openProject(idx,false));projectGrid.append(b);
  });
}
function setFilter(value){filter=value;document.querySelectorAll(".filter").forEach(b=>{const active=b.dataset.filter===value;b.classList.toggle("active",active);b.setAttribute("aria-pressed",String(active))});renderProjects();}
document.querySelectorAll(".filter").forEach(b=>b.addEventListener("click",()=>setFilter(b.dataset.filter)));
// Video production is a standalone case; expose its category as a distinct filter.
const vid=el("button","filter","Video production");vid.dataset.filter="Video production";vid.setAttribute("aria-pressed","false");vid.addEventListener("click",()=>setFilter(vid.dataset.filter));document.querySelector(".filters").append(vid);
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
 $("case-category").textContent=p.category;$("case-title").textContent=p.name;$("case-subtitle").textContent=p.subtitle;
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
const menu=$("menu"),nav=$("nav");menu.addEventListener("click",()=>{const open=menu.getAttribute("aria-expanded")==="true";menu.setAttribute("aria-expanded",String(!open));nav.classList.toggle("open",!open)});nav.querySelectorAll("a").forEach(a=>a.addEventListener("click",()=>{menu.setAttribute("aria-expanded","false");nav.classList.remove("open")}));
renderProjects();
function deepLink(){const id=location.hash.startsWith("#project=")?location.hash.slice(9):"";const i=projects.findIndex(p=>p.id===id);if(i>=0){document.getElementById("work").scrollIntoView({behavior:"instant"});openProject(i,false)}}
window.addEventListener("hashchange",deepLink);deepLink();
