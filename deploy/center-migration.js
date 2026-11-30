// Private, browser-side import. No credentials or customer data are bundled.
const MIG_TABS=['السجل المركزي','موافقات متجر الخدمات','تنفيذ متجر الخدمات','تجهيز وتسليم الخدمات','مهام وكلاء المركز','نتائج وكلاء المركز'];
let migBusy=false;
function migPanel(){
 const state=db.migration||{},tabs=state.counts||{},idx=db.driveIndex||{};
 return '<section class="panel" style="margin:12px 0"><h2>مركز نقل البيانات والتكاملات</h2><p class="note">استيراد مباشر من Google إلى الخزنة المشفرة. الملفات تُفهرس بروابطها الأصلية؛ لا تُنسخ محتوياتها أو تُغيّر صلاحياتها.</p><div class="actions"><button class="pbtn" id="migAll">استيراد جميع سجلات سحاب</button><button class="subbtn" id="migDrive">'+(idx.next?'متابعة فهرسة Drive':'فهرسة Drive')+'</button><button class="subbtn" id="migView">عرض جداول التشغيل</button></div><p class="note" id="migStatus">'+escape(state.at?'آخر استيراد: '+state.at+' · '+Object.values(tabs).reduce((a,b)=>a+b,0)+' صف · '+(idx.files?.length||0)+' ملف مفهرس':'جاهز للاستيراد بعد ربط Google')+'</p><p class="note">حالة Drive: '+(idx.complete?'اكتمل الفهرس المتاح':idx.next?'توجد صفحات أخرى':'لم تكتمل الفهرسة')+' — الحفظ على الخادم من قسم الخزنة المركزية.</p><div id="migTables"></div></section>';
}
function migStatus(s){const n=$('migStatus');if(n)n.textContent=s;toast(s);}
function migView(){
 const node=$('migTables');if(!node)return;
 const t=db.opsTables||{};
 node.innerHTML=Object.entries(t).map(([name,rows])=>'<details><summary>'+escape(name)+' · '+Math.max(0,rows.length-1)+'</summary><div style="overflow:auto"><table style="width:100%;border-collapse:collapse">'+rows.slice(0,501).map((row,i)=>'<tr>'+row.map(v=>'<td style="padding:8px;border-bottom:1px solid #253448;min-width:110px">'+(i===0?'<b>'+escape(v)+'</b>':escape(v))+'</td>').join('')+'</tr>').join('')+'</table></div></details>').join('')+(Object.keys(t).length?'':'<p>استورد جداول التشغيل أولًا.</p>');
}
function migConvert(row){
 const x=fromSheetValues(row),s=String(row[3]||'');
 if(/منجز|مكتمل|تم التنفيذ/.test(s))x.status='done';
 else if(/يحتاج|بانتظار|غير منشور|غير مفعل|تعثر/.test(s))x.status='wait';
 else if(/فكرة|مقترح/.test(s))x.status='idea';
 else if(/منشور|موثق/.test(s))x.status='live';
 x.sourceStatus=s;
 if(x.title==='Sahab Command Center — المركز الخاص'){x.url='https://sahab.agency/command-center/';x.status='live';}
 return x;
}
function migMerge(rows){
 const map=new Map(db.records.map(x=>[(x.type+'|'+x.title).trim().toLowerCase(),x]));
 let added=0;
 for(const row of rows){
  if(!row[1])continue;const x=migConvert(row);if(!x.title)continue;
  const key=(x.type+'|'+x.title).trim().toLowerCase(),old=map.get(key);
  if(old){old.sourceStatus=x.sourceStatus;if(x.url&&!old.url)old.url=x.url;if(x.title==='Sahab Command Center — المركز الخاص')old.url=x.url;continue;}
  const rec=makeRecord({...x,origin:'central-register',pendingSync:false,syncedFromGoogle:true});db.records.push(rec);map.set(key,rec);added++;
 }
 return added;
}
async function migAll(){
 if(migBusy||!db)return;migBusy=true;
 const owner=db;
 try{
  if(!googleToken&&!await connectGoogle())return;
  const token=googleToken;
  const params=new URLSearchParams({fields:'sheets(properties(title,gridProperties(rowCount,columnCount))),'});
  params.set('fields','sheets(properties(title,gridProperties(rowCount,columnCount)))');
  const root='https://sheets.googleapis.com/v4/spreadsheets/'+GOOGLE_SHEET_ID;
  const metadata=await googleFetch(root+'?'+params.toString());
  const tables={},counts={};
  for(const name of MIG_TABS){
   const p=metadata.sheets?.find(s=>s.properties.title===name)?.properties;
   if(!p)throw Error('الجدول غير متاح: '+name);
   const max=Math.min(p.gridProperties.rowCount,10000),cols=Math.min(p.gridProperties.columnCount,26);
   if(max!==p.gridProperties.rowCount||cols!==p.gridProperties.columnCount)throw Error('الجدول يتجاوز حد الاستيراد الآمن: '+name);
   const range=encodeURIComponent("'"+name+"'!A1:"+String.fromCharCode(64+cols)+max);
   const result=await googleFetch(root+'/values/'+range);
   const rows=(result.values||[]).filter((row,i)=>i===0||row.some(v=>v!==''&&v!==null));
   tables[name]=rows;counts[name]=Math.max(0,rows.length-1);
  }
  if(db!==owner||googleToken!==token)throw Error('تغيرت جلسة الخزنة. أعد الاستيراد.');
  const added=migMerge(tables[MIG_TABS[0]].slice(1));
  db.opsTables=tables;
  const existingTasks=new Set(db.records.filter(x=>x.type==='task').map(x=>x.title));
  const hubAdded=hubTasks();
  // Local task drafts are not automatically written to Sheets by this import.
  for(const x of db.records)if(x.type==='task'&&!existingTasks.has(x.title)&&(x.tags||[]).includes(HUB_TAG))x.pendingSync=false;
  db.migration={at:new Date().toISOString(),counts,added,hubAdded};
  await save();draw();
  migStatus('استوردت '+Object.values(counts).reduce((a,b)=>a+b,0)+' صفًا · '+added+' سجلًا جديدًا · '+hubAdded+' مسارًا جديدًا');
 }catch(e){migStatus(e.message||'تعذر الاستيراد');}finally{migBusy=false;}
}
async function migDrive(){
 if(migBusy||!db)return;migBusy=true;
 const owner=db;
 try{
  if(!googleToken&&!await connectGoogle())return;
  const token=googleToken,prior=db.driveIndex||{};
  if(prior.complete&&!confirm('الفهرس مكتمل. هل تريد إعادة فحص Drive من البداية؟'))return;
  let cursor=prior.complete?'':prior.next||'',index=new Map((prior.complete?[]:prior.files||[]).map(x=>[x.id,x])),seen=0,incomplete=false;
  do{
   const params=new URLSearchParams({pageSize:'100',q:'trashed = false',fields:'nextPageToken,incompleteSearch,files(id,name,mimeType,webViewLink,modifiedTime)',includeItemsFromAllDrives:'true',supportsAllDrives:'true'});
   if(cursor)params.set('pageToken',cursor);
   const result=await googleFetch('https://www.googleapis.com/drive/v3/files?'+params.toString());
   if(result.incompleteSearch)incomplete=true;
   for(const f of result.files||[])if(f.id&&f.name)index.set(f.id,{id:f.id,name:f.name,mimeType:f.mimeType||'',url:urlOK(f.webViewLink||''),modifiedTime:f.modifiedTime||''});
   cursor=result.nextPageToken||'';seen++;
  }while(cursor&&seen<5);
  if(db!==owner||googleToken!==token)throw Error('تغيرت جلسة الخزنة.');
  db.driveIndex={files:[...index.values()],next:cursor,complete:!cursor&&!incomplete,incomplete:incomplete||!!prior.incomplete,at:new Date().toISOString()};
  await save();draw();migStatus('فُهرس '+index.size+' عنصرًا'+(cursor?'؛ اضغط متابعة لإكمال الباقي':incomplete?'؛ Google أفاد بنتائج غير مكتملة':'؛ انتهت الصفحات المتاحة'));
 }catch(e){migStatus(e.message||'تعذرت الفهرسة');}finally{migBusy=false;}
}
function migDriveResults(){
 const q=String($('migDriveQuery')?.value||'').trim().toLowerCase(),out=$('migDriveResults');
 if(!out)return;
 const rows=(db.driveIndex?.files||[]).filter(x=>!q||x.name.toLowerCase().includes(q)).slice(0,100);
 out.innerHTML=rows.map(f=>'<div class="boxline"><div style="flex:1"><b>'+escape(f.name)+'</b><p>'+escape(f.mimeType)+'</p></div>'+(f.url?'<a class="subbtn" target="_blank" rel="noopener noreferrer" href="'+escape(f.url)+'">فتح</a>':'')+'</div>').join('')||'<p>لا توجد نتائج في الفهرس.</p>';
}
function migDrivePanel(){return '<section class="panel" style="margin:12px 0"><h2>فهرس Drive المشفر · '+(db.driveIndex?.files?.length||0)+'</h2><div class="filterbar"><input id="migDriveQuery" placeholder="بحث في الفهرس المحلي"><button class="subbtn" id="migDriveSearch">بحث</button><button class="subbtn" id="migDrive">متابعة الفهرسة</button></div><div id="migDriveResults"></div></section>';}
document.addEventListener('click',e=>{if(!db)return;switch(e.target.id){case 'migAll':migAll();break;case 'migDrive':migDrive();break;case 'migView':migView();break;case 'migDriveSearch':migDriveResults();break;}});
