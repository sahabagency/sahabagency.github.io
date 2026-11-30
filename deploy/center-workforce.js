// Private Workforce interface: explicit task submission and draft review only.
const WF_GROUPS=[
 ['البحث والمحتوى',['لاقط الترند','باحث الجمهور','صياد الكلمات','كاتب المنشورات','كاتب الإيميلات']],
 ['استوديو التصميم',['صانع الفيديو','المصمم','المعلق الصوتي','المونتير','مكتب الموافقة']],
 ['النشر والمجتمع',['المجدول','ناشر الريلز','ناشر الفيديو الطويل','التعليقات والرسائل','التصعيد لإنسان']],
 ['الإيميل والمتابعة',['النشرة البريدية','سلاسل الإيميل','الهدية المجانية','مقسم الجمهور','استرجاع العملاء']],
 ['العملاء والحجوزات',['لاقط العملاء','مقيم العملاء','حاجز المواعيد','المذكر','رابط الدفع']],
 ['البحث والموقع',['كاتب السيو','متابع الترتيب','محدث الصفحات','معيد التدوير','نماذج العملاء']],
 ['حلقة الأرقام',['محلل المنشورات','متابع الاتصالات','متابع المبيعات','محلل الإيميلات','مغذي الحلقة']],
 ['المنسق المركزي',['المنسق المركزي']]
];
const WF_ROLES=new Set(WF_GROUPS.flatMap(([g,roles])=>[g,...roles]));
const WF_LABELS={running:'قيد المعالجة',done:'مسودة للمراجعة',review:'تحتاج مراجعة',failed:'تعذر التنفيذ',queued:'بانتظار المعالجة'};
let wfBusy=false,wfSnapshot=null;
function wfStatus(msg){const el=$('wfStatus');if(el)el.textContent=msg;toast(msg);}
function wfVisible(){return wfSnapshot?.owner===db?wfSnapshot:{jobs:[],at:null};}
function wfRows(queue,events){
 const latest=new Map(events.filter(r=>r.length>=2).map(r=>[String(r[0]),r]));
 const unique=new Map();
 for(const r of queue){
  if(!String(r[0]||'').startsWith('wf-')||!String(r[2]||'').startsWith('Workforce | '))continue;
  const role=String(r[2]).slice('Workforce | '.length);
  if(!WF_ROLES.has(role))continue;
  const ev=latest.get(String(r[0]));let title='';
  try{title=String(JSON.parse(r[3]).assignment||'');}catch{}
  unique.set(String(r[0]),{id:String(r[0]),role,title,state:ev?.[1]||'queued',result:String(ev?.[2]||''),time:String(ev?.[3]||r[4]||''),error:String(ev?.[4]||'')});
 }
 return [...unique.values()].reverse();
}
function wfPage(){
 const snapshot=wfVisible(),jobs=snapshot.jobs,approvals=db.workforceApprovals||{};
 const groupCards=WF_GROUPS.map(([g,roles])=>'<section class="panel"><h3>'+escape(g)+'</h3><p class="note">'+roles.length+' وظائف</p><div class="actions">'+roles.map(role=>'<button class="subbtn" data-wf-role="'+escape(role)+'">'+escape(role)+'</button>').join('')+'</div></section>').join('');
 const rows=jobs.slice(0,100).map(j=>'<section class="panel"><div class="panelhead"><h3>'+escape(j.title||j.role)+'</h3><span class="pill">'+escape(WF_LABELS[j.state]||j.state)+'</span></div><p class="note">'+escape(j.role)+' · '+escape(j.time)+'</p>'+(j.result?'<details><summary>عرض المخرجات</summary><p style="white-space:pre-wrap;overflow-wrap:anywhere">'+escape(j.result)+'</p></details>':'')+(j.error?'<p class="note">'+escape(j.error)+'</p>':'')+(j.state==='done'?'<div class="actions"><button class="subbtn" data-wf-review="'+escape(j.id)+'" data-wf-decision="approved">اعتماد المسودة محليًا</button><button class="subbtn" data-wf-review="'+escape(j.id)+'" data-wf-decision="changes">تحتاج تعديلًا</button></div><p class="note">'+(approvals[j.id]?.state==='approved'?'معتمدة محليًا — لم تُنشر':approvals[j.id]?.state==='changes'?'تحتاج تعديلًا':'بانتظار قرارك')+'</p>':'')+'</section>').join('');
 return header('Sahab AI Workforce','36 وظيفة ضمن منظومة سحاب، تُرسل المهام إلى سجل خاص لمعالجة المسودات عبر مهمة ChatGPT المجدولة. لا نشر أو إرسال أو دفع آلي.')
 +'<div class="grid4">'+[['الوظائف',36],['طلبات مقروءة',jobs.length],['بانتظار المعالجة',jobs.filter(j=>j.state==='queued'||j.state==='running').length],['مسودات جاهزة',jobs.filter(j=>j.state==='done').length]].map(([k,v])=>'<div class="metric"><small>'+k+'</small><strong>'+v+'</strong></div>').join('')+'</div>'
 +'<section class="panel" style="margin:16px 0"><h2>إرسال مهمة فعلية</h2><p class="note">تستفيد من اتصال Google الخاص بك. لا تدخل أسرارًا أو بيانات عملاء حساسة. اختر وظيفة واكتب المطلوب. معالجة مجدولة بالساعة (حتى 3 طلبات في الدورة)، وليست عملية فورية. آخر تحديث: '+escape(snapshot.at||'لم يتم الفحص')+'</p><div class="field"><label>الدور</label><select id="wfRole">'+WF_GROUPS.map(([g,roles])=>'<optgroup label="'+escape(g)+'">'+roles.map(role=>'<option value="'+escape(role)+'">'+escape(role)+'</option>').join('')+'</optgroup>').join('')+'</select></div><div class="field"><label>عنوان المهمة</label><input id="wfTitle" maxlength="160" placeholder="مثال: إعداد خطة محتوى سحاب لهذا الأسبوع"></div><div class="field"><label>التوجيه والمعلومات اللازمة</label><textarea id="wfBrief" rows="5" maxlength="4000" placeholder="الهدف والجمهور والمنتج والمخرج المطلوب"></textarea></div><div class="actions"><button class="pbtn" id="wfSend">إرسال إلى طابور الوكلاء</button><button class="subbtn" id="wfRefresh">ربط Google / تحديث النتائج</button></div><p id="wfStatus" class="note"></p></section>'
 +'<div class="cards">'+groupCards+'</div><h2 style="margin-top:20px">الطلبات والمخرجات والموافقات</h2><div class="stack">'+(rows||'<p class="note">اضغط تحديث النتائج لاستيراد الطلبات الموجودة.</p>')+'</div>';
}
async function wfRead(){
 const base='https://sheets.googleapis.com/v4/spreadsheets/'+GOOGLE_SHEET_ID+'/values/';
 const [q,e]=await Promise.all(['مهام وكلاء المركز','نتائج وكلاء المركز'].map(tab=>googleFetch(base+encodeURIComponent("'"+tab+"'!A2:E"))));
 return {queue:q.values||[],events:e.values||[]};
}
async function wfRefresh(){
 if(wfBusy||!db)return;wfBusy=true;const owner=db;
 try{if(!googleToken&&!await connectGoogle())return;const token=googleToken;const data=await wfRead();
 if(db!==owner||token!==googleToken)return;
 wfSnapshot={owner,jobs:wfRows(data.queue,data.events),at:new Date().toISOString()};
 draw();wfStatus('تم تحديث '+wfSnapshot.jobs.length+' طلبًا من السجل الخاص');
 }catch(e){wfStatus(e.message||'تعذر تحديث النتائج');}finally{wfBusy=false;}
}
async function wfSubmit(){
 if(wfBusy||!db)return;
 const role=String($('wfRole')?.value||''),title=String($('wfTitle')?.value||'').trim(),brief=String($('wfBrief')?.value||'').trim();
 if(!WF_ROLES.has(role)||!title||!brief||title.length>160||brief.length>4000)return wfStatus('اختر الدور واكتب عنوانًا وتوجيهًا ضمن الحد المسموح.');
 if(!confirm('حفظ هذا الطلب في سجل سحاب الخاص لمعالجته كمسودة؟ لن يتم نشر أو إرسال أو دفع أي شيء.'))return;
 wfBusy=true;const owner=db;
 try{if(!googleToken&&!await connectGoogle())return;const token=googleToken;
 const context=JSON.stringify({title:'Sahab AI Workforce',assignment:title,brief}),fullRole='Workforce | '+role;
 const h=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(fullRole+'\n'+context));
 const id='wf-'+Array.from(new Uint8Array(h),x=>x.toString(16).padStart(2,'0')).join('');
 const data=await wfRead();if(db!==owner||token!==googleToken)return;
 if(data.queue.some(r=>r[0]===id)){wfStatus('الطلب نفسه موجود مسبقًا. حدّث النتائج أو اكتب توجيهًا مختلفًا.');return;}
 const row=[id,crypto.randomUUID(),fullRole,context,new Date().toISOString()];
 const url='https://sheets.googleapis.com/v4/spreadsheets/'+GOOGLE_SHEET_ID+'/values/'+encodeURIComponent("'مهام وكلاء المركز'!A:E")+':append?valueInputOption=RAW&insertDataOption=INSERT_ROWS';
 await googleFetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({values:[row]})});
 if(db!==owner||token!==googleToken)return;
 wfSnapshot={owner,jobs:wfRows([...data.queue,row],data.events),at:new Date().toISOString()};draw();wfStatus('تم تسجيل الطلب؛ ينتظر الدورة المجدولة. لا يعتبر منجزًا بعد.');
 }catch(e){wfStatus(e.message||'تعذر إرسال المهمة');}finally{wfBusy=false;}
}
async function wfReview(id,decision){
 if(!db||!['approved','changes'].includes(decision)||!wfVisible().jobs.some(j=>j.id===id&&j.state==='done'))return;
 if(!confirm('تسجيل قرارك داخل الخزنة فقط؟ هذا لا ينشر المحتوى أو ينفذ أي إجراء خارجي.'))return;
 db.workforceApprovals??={};db.workforceApprovals[id]={state:decision,at:new Date().toISOString()};await save();draw();wfStatus('تم حفظ قرار المراجعة محليًا.');
}
document.addEventListener('click',e=>{
 if(!db)return;const el=e.target.closest?.('button');if(!el)return;
 if(el.id==='wfSend')wfSubmit();
 if(el.id==='wfRefresh')wfRefresh();
 if(el.dataset.wfRole&&WF_ROLES.has(el.dataset.wfRole)&&$('wfRole')){$('wfRole').value=el.dataset.wfRole;$('wfTitle')?.focus();}
 if(el.dataset.wfReview)wfReview(el.dataset.wfReview,el.dataset.wfDecision).catch(e=>wfStatus(e.message));
});
