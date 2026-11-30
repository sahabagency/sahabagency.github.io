#!/usr/bin/env python3
"""Build the self-hosted WordPress package from the existing Command Center."""
from pathlib import Path
import base64, json, zipfile, re
root=Path(__file__).resolve().parent.parent
source=root/"command-center"
files=["index.html","runtime.js","intelligence.js","scheduled-agents.js","manifest.webmanifest","icon.svg"]
payload={}
for name in files:
    data=(source/name).read_bytes()
    if name=="index.html":
        html=data.decode("utf-8")
        # Never allow an offline cache of the private dashboard on the WP origin.
        html,n=re.subn(r"if\('serviceWorker' in navigator&&location\.protocol==='https:'\)navigator\.serviceWorker\.register\('\./sw\.js'\)\.catch\(\(\)=>\{\}\);","/* Private WordPress deployment: service worker disabled. */",html)
        assert n==1, "Service-worker registration changed; review before deploying"
        html=html.replace("https://sahabagency.github.io</code>","https://sahab.agency</code>")
        assert "function hubPage()" in html, "Automation Hub missing"
        assert "sahab-command-center-v1" in html, "Vault compatibility missing"
        # Authenticated backup import is a full restore, preserving IDs, relations and metadata.
        start=html.index("async function importVault(file){")
        end=html.index("\nfunction merge(items){",start)
        html=html[:start]+"async function importVault(file){\n const incoming=JSON.parse(await file.text());\n if(incoming.v===1&&incoming.salt&&incoming.iv){\n  const p=prompt('أدخل كلمة مرور النسخة المستوردة:');if(!p)return;\n  const old=db,password=passphrase,stamp=JSON.stringify(db);\n  const restored=await decodeVault(incoming,p);\n  if(!restored||!Array.isArray(restored.records)||!restored.records.every(x=>x&&typeof x.id==='string'&&typeof x.title==='string'&&TYPES[x.type]))throw Error('نسخة خزنة غير صالحة');\n  if(!confirm('استعادة كاملة لـ '+restored.records.length+' سجلًا بكل روابطها وبياناتها؟ سيتم حفظ نسخة مشفرة من الخزنة الحالية محليًا ثم استبدالها بالنسخة المستوردة.'))return;\n  await saveQueue;\n  const next=JSON.stringify(await encodeVault(restored,password));\n  if(old!==db||password!==passphrase||stamp!==JSON.stringify(db))throw Error('تغيرت الخزنة أثناء الاستعادة. أعد المحاولة.');\n  const previous=localStorage.getItem(KEY);\n  if(previous)localStorage.setItem(KEY+'-previous-encrypted',previous);\n  localStorage.setItem(KEY,next);\n  runtime.lock();googleToken='';googleEmail='';googleClient=null;driveResults=[];\n  localStorage.removeItem('center-last-sync-v1');\n  db=restored;draw();toast('تمت استعادة الخزنة كاملة مع المعرفات والروابط');\n  return;\n }\n if(!Array.isArray(incoming.records))throw Error('ملف غير مدعوم');\n if(!confirm('سيتم دمج '+incoming.records.length+' سجلًا. متابعة؟'))return;\n merge(incoming.records);await save();draw();toast('اكتمل دمج السجلات');\n}"+html[end:]
        html=html.replace("https://sahabagency.github.io إلى Authorized JavaScript origins","https://sahab.agency إلى Authorized JavaScript origins")
        html=html.replace("يُدمج ملف البداية أو تُستعاد نسخة الاحتياط","ملف الخزنة المشفر يستعيد جميع البيانات؛ ملفات الجرد تُدمج")
        # Administrator-authenticated, explicit encrypted backups on the WordPress server.
        html=html.replace("function settings(){return header(","\nfunction wpVaultPanel(){\n return '<section class=\"panel\" style=\"margin:12px 0\"><div class=\"panelhead\"><h2>الخزنة المركزية المشفرة — سحاب</h2><span class=\"pill\">نسخ احتياطي على الاستضافة</span></div><p class=\"note\">يحفظ الخادم البيانات المشفرة فقط. كلمة مرور الخزنة تبقى على جهازك. لا تتم الكتابة فوق نسخة أخرى تلقائيًا.</p><p id=\"wpVaultStatus\" class=\"note\">افحص حالة النسخة المركزية أولًا.</p><div class=\"actions\"><button class=\"subbtn\" id=\"wpVaultCheck\">فحص النسخة المركزية</button><button class=\"pbtn\" id=\"wpVaultBackup\">حفظ نسخة مشفرة على سحاب</button><button class=\"subbtn\" id=\"wpVaultRestore\">استعادة نسخة الخادم</button></div></section>';\n}\nlet wpVaultBusy=false;\nasync function wpVaultRequest(op,extra={}){\n const cfg=window.SAHAB_WP_VAULT;\n if(!cfg)throw Error('إعداد الاتصال بالخادم غير متاح. أعد تحميل الصفحة.');\n const payload=new URLSearchParams({action:'sahab_center_vault',nonce:cfg.nonce,op,...extra});\n const response=await fetch(cfg.url,{method:'POST',credentials:'same-origin',cache:'no-store',body:payload});\n let result;try{result=await response.json();}catch(e){throw Error('تعذر قراءة استجابة الخادم. أعد تسجيل الدخول.');}\n if(!response.ok||!result.success)throw Error(result.data?.message||'تعذر الوصول للخزنة المركزية');\n return result.data;\n}\nfunction wpVaultMessage(msg){const e=$('wpVaultStatus');if(e)e.textContent=msg;toast(msg);}\nasync function wpVaultAction(action){\n if(wpVaultBusy||!db||!passphrase)return;\n wpVaultBusy=true;\n const old=db,password=passphrase,stamp=JSON.stringify(db);\n const stable=()=>old===db&&password===passphrase&&stamp===JSON.stringify(db);\n try{\n  const remote=await wpVaultRequest('read');\n  if(!stable())throw Error('تغيرت الخزنة أثناء الاتصال. أعد المحاولة.');\n  if(action==='check'){wpVaultMessage(remote.exists?'توجد نسخة مركزية مشفرة · '+remote.updated:'لا توجد نسخة مركزية بعد.');return;}\n  if(action==='backup'){\n   if(!confirm(remote.exists?'توجد نسخة محفوظة على سحاب. هل تريد استبدالها بالنسخة الحالية؟':'حفظ نسخة مشفرة من خزنتك الحالية على استضافة سحاب؟'))return;\n   await saveQueue;\n   if(!stable())throw Error('تغيرت الخزنة. أعد المحاولة.');\n   const box=localStorage.getItem(KEY);\n   if(!box)throw Error('لا توجد خزنة محلية محفوظة.');\n   await wpVaultRequest('write',{revision:remote.revision||'',box});\n   wpVaultMessage('تم حفظ نسخة الخزنة المشفرة على استضافة سحاب');return;\n  }\n  if(!remote.exists)throw Error('لا توجد نسخة لاستعادتها بعد.');\n  const p=prompt('أدخل كلمة مرور الخزنة التي حُفظت بها نسخة الخادم:');if(!p)return;\n  const restored=await decodeVault(remote.box,p);\n  if(!restored||!Array.isArray(restored.records)||!restored.records.every(x=>x&&typeof x.id==='string'&&typeof x.title==='string'&&TYPES[x.type]))throw Error('نسخة غير صالحة');\n  if(!confirm('استعادة '+restored.records.length+' سجلًا من الخادم؟ سيتم حفظ النسخة الحالية مشفرة كنسخة احتياطية محلية.'))return;\n  await saveQueue;\n  const next=JSON.stringify(await encodeVault(restored,password));\n  if(!stable())throw Error('تغيرت الخزنة. أعد المحاولة.');\n  const previous=localStorage.getItem(KEY);\n  if(previous)localStorage.setItem(KEY+'-previous-encrypted',previous);\n  localStorage.setItem(KEY,next);runtime.lock();googleToken='';googleEmail='';googleClient=null;driveResults=[];localStorage.removeItem('center-last-sync-v1');\n  db=restored;draw();wpVaultMessage('تم استعادة الخزنة المركزية بكامل السجلات');\n }catch(e){wpVaultMessage(e.message||'تعذر الاتصال');}finally{wpVaultBusy=false;}\n}\ndocument.addEventListener('click',e=>{const actions={wpVaultCheck:'check',wpVaultBackup:'backup',wpVaultRestore:'restore'};const action=actions[e.target.id];if(action)wpVaultAction(action);});\n\nfunction settings(){return header(",1)
        anchor="header('إعدادات الخزنة','الخصوصية، نقل البيانات بين الأجهزة، والنسخ الاحتياطي.')+"
        assert anchor in html and "function wpVaultPanel()" in html
        html=html.replace(anchor,anchor+"wpVaultPanel()+",1)
        migration=(root/"deploy"/"center-migration.js").read_text(encoding="utf-8")
        marker="function settings(){return header("
        assert marker in html
        html=html.replace(marker,migration+"\n"+marker,1)
        html=html.replace('wpVaultPanel()+','wpVaultPanel()+migPanel()+',1)
        html=html.replace("function drivePage(){","function drivePage(){",1)
        anchor="return header('ملفات Google Drive','بحث حي داخل ملفات حسابك بعد ربط Google، بما فيها الملفات غير المسجلة مسبقًا في مركز القيادة.')"
        assert anchor in html
        html=html.replace(anchor,anchor+"+migDrivePanel()",1)
        anchor="function portfolioControl(){"
        assert anchor in html
        html=html.replace("+runtime.panel()+'<section class=\"panel\"><h2>مشاريعك داخل المركز", "+migPanel()+runtime.panel()+'<section class=\"panel\"><h2>مشاريعك داخل المركز",1)
        assert "+migPanel()+runtime.panel()" in html
        workforce=(root/"deploy"/"center-workforce.js").read_text(encoding="utf-8")
        marker="function settings(){return header("
        assert marker in html and "const NAV=[" in html
        html=html.replace(marker,workforce+"\n"+marker,1)
        html=html.replace("const NAV=[","const NAV=[['workforce','✦','AI Workforce'],",1)
        assert "page==='automationhub'?hubPage():" in html
        html=html.replace("page==='automationhub'?hubPage():","page==='workforce'?wfPage():page==='automationhub'?hubPage():",1)
        html=html.replace("الطلبات والمخرجات والموافقات</h2>", "الطلبات والمخرجات والموافقات</h2><p><a class=\"subbtn\" href=\"/wp-admin/admin.php?page=sahab-requests\">طلبات العملاء والتجارب</a></p>",1)
        # Validate the generated inline application in CI as well as PHP.
        (root/"dist").mkdir(exist_ok=True)
        inline=re.findall(r"<script>(.*?)</script>",html,re.S)
        assert len(inline)==1
        (root/"dist"/"center-inline.js").write_text(inline[0],encoding="utf-8")
        data=html.encode("utf-8")
    payload[name]=base64.b64encode(data).decode("ascii")
php="""<?php
/**
 * Plugin Name: Sahab Command Center
 * Description: Private administrator-only Command Center served on the same WordPress origin.
 * Version: 1.5.0
 * Requires PHP: 7.4
 */
defined('ABSPATH') || exit;
require_once __DIR__ . '/sahab-intake.php';
add_action('template_redirect', function () {
    $request = wp_parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH);
    $base = rtrim(wp_parse_url(home_url('/command-center/'), PHP_URL_PATH), '/') . '/';
    if ($request === rtrim($base, '/')) {
        wp_safe_redirect(home_url('/command-center/'), 302); exit;
    }
    if (!is_string($request) || strpos($request, $base) !== 0) return;
    if (!defined('DONOTCACHEPAGE')) define('DONOTCACHEPAGE', true);
    nocache_headers();
    header('Cache-Control: private, no-store, max-age=0', true);
    header('X-Robots-Tag: noindex, nofollow', true);
    header('X-Content-Type-Options: nosniff', true);
    header('X-Frame-Options: DENY', true);
    $asset = substr($request, strlen($base));
    if (!is_user_logged_in() || !current_user_can('manage_options')) {
        if ($asset === '' && !is_user_logged_in()) {
            wp_safe_redirect(wp_login_url(home_url('/command-center/'))); exit;
        }
        status_header(403); exit;
    }
    if ($asset === '') $asset = 'index.html';
    $types = [
      'index.html'=>'text/html; charset=UTF-8',
      'runtime.js'=>'application/javascript; charset=UTF-8',
      'intelligence.js'=>'application/javascript; charset=UTF-8',
      'scheduled-agents.js'=>'application/javascript; charset=UTF-8',
      'manifest.webmanifest'=>'application/manifest+json',
      'icon.svg'=>'image/svg+xml'
    ];
    if (!isset($types[$asset])) { status_header(404); exit; }
    $assets = require __DIR__ . '/assets.php';
    $bytes = base64_decode($assets[$asset] ?? '', true);
    if ($bytes === false || $bytes === '') { status_header(500); exit; }
    status_header(200);
    header('Content-Type: ' . $types[$asset], true);
    if ($asset === 'index.html') {
        $config = wp_json_encode(['url'=>admin_url('admin-ajax.php'),'nonce'=>wp_create_nonce('sahab_center_vault')], JSON_HEX_TAG|JSON_HEX_AMP|JSON_HEX_APOS|JSON_HEX_QUOT);
        $bytes = str_replace('</head>', '<script>window.SAHAB_WP_VAULT='.$config.';</script></head>', $bytes);
    }
    echo $bytes; exit;
}, -100);

add_action('wp_ajax_sahab_center_vault', function () {
    if (!is_user_logged_in() || !current_user_can('manage_options') || !check_ajax_referer('sahab_center_vault', 'nonce', false)) {
        wp_send_json_error(['message'=>'Access denied'], 403);
    }
    nocache_headers();
    global $wpdb;
    $key = 'sahab_center_vault_v1_' . get_current_user_id();
    $op = isset($_POST['op']) && is_string($_POST['op']) ? sanitize_key(wp_unslash($_POST['op'])) : '';
    $raw = $wpdb->get_var($wpdb->prepare("SELECT option_value FROM {$wpdb->options} WHERE option_name = %s", $key));
    $rev = $raw === null ? '' : hash('sha256', $raw);
    if ($op === 'read') {
        $entry = $raw === null ? null : json_decode($raw, true);
        if ($raw !== null && !is_array($entry)) wp_send_json_error(['message'=>'Stored backup invalid'], 500);
        wp_send_json_success(['exists'=>$raw!==null,'revision'=>$rev,'updated'=>$entry['updated']??null,'box'=>$entry['box']??null]);
    }
    if ($op !== 'write') wp_send_json_error(['message'=>'Invalid operation'], 400);
    $expected = isset($_POST['revision']) && is_string($_POST['revision']) ? wp_unslash($_POST['revision']) : '';
    if (!hash_equals($rev, $expected)) wp_send_json_error(['message'=>'Backup changed. Refresh before replacing.'], 409);
    $input = isset($_POST['box']) && is_string($_POST['box']) ? wp_unslash($_POST['box']) : '';
    if (strlen($input)>2000000) wp_send_json_error(['message'=>'Backup exceeds 2 MB limit'], 413);
    $box = json_decode($input,true);
    if (!is_array($box) || ($box['v']??null)!==1) wp_send_json_error(['message'=>'Invalid encrypted vault'],400);
    foreach (['salt','iv','data'] as $field) {
        if (!isset($box[$field]) || !is_string($box[$field]) || base64_decode($box[$field],true)===false) wp_send_json_error(['message'=>'Invalid encrypted vault'],400);
    }
    if (strlen(base64_decode($box['salt'],true))!==16 || strlen(base64_decode($box['iv'],true))!==12 || strlen(base64_decode($box['data'],true))<16) wp_send_json_error(['message'=>'Invalid encrypted vault'],400);
    $entry = ['updated'=>gmdate('c'),'box'=>['v'=>1,'salt'=>$box['salt'],'iv'=>$box['iv'],'data'=>$box['data']]];
    $next = wp_json_encode($entry);
    if ($raw===null) {
        $ok = $wpdb->query($wpdb->prepare("INSERT IGNORE INTO {$wpdb->options} (option_name,option_value,autoload) VALUES (%s,%s,'no')",$key,$next));
    } else {
        $ok = $wpdb->query($wpdb->prepare("UPDATE {$wpdb->options} SET option_value=%s WHERE option_name=%s AND BINARY option_value=BINARY %s",$next,$key,$raw));
    }
    if ($ok!==1) wp_send_json_error(['message'=>'Backup not written; it may have changed. Recheck.'],409);
    wp_cache_delete($key,'options');
    wp_cache_delete('notoptions','options');
    wp_send_json_success(['revision'=>hash('sha256',$next),'updated'=>$entry['updated']]);
});
"""
assets_php="<?php\n defined('ABSPATH') || exit;\nreturn [\n"+''.join("  '"+name+"' => '"+b64+"',\n" for name,b64 in payload.items())+"];\n"
readme="""Sahab Command Center — migration instructions
1. Export the existing encrypted vault from the original dashboard BEFORE installing; keep it and the password.
2. Upload this plugin in WordPress > Plugins > Add New > Upload Plugin. Activate.
3. Log in as a WordPress administrator and open https://sahab.agency/command-center/.
4. Unlock/create the local vault using the original passphrase, then use Settings > Import encrypted backup.
5. Verify records, Automation Hub, and all assets. Do not delete the old dashboard or vault until verified.
6. Add https://sahab.agency to the existing Google OAuth authorized JavaScript origins and reconnect Google.
7. Exclude /command-center/ and /command-center/* from host/CDN/page cache. Test anonymous requests to page and all assets: login redirect or 403 only.
8. Keep existing scheduled jobs and independent APIs on their current hosts; this plugin migrates the dashboard only. External APIs and background workers require separate migration/configuration; no credentials are bundled.
Rollback: deactivate this plugin. Existing private WordPress gateway remains. Do not uninstall any existing plugin or overwrite unrelated pages.
"""
out=root/"dist"
out.mkdir(exist_ok=True)
with zipfile.ZipFile(out/"sahab-command-center.zip","w",zipfile.ZIP_DEFLATED) as z:
    for name,data in [("sahab-command-center.php",php),("assets.php",assets_php),("README.txt",readme),("sahab-intake.php",(root/"deploy"/"sahab-intake.php").read_text(encoding="utf-8"))]:
        z.writestr("sahab-command-center/"+name,data)
with zipfile.ZipFile(out/"sahab-command-center.zip") as z:
    assert z.testzip() is None
    assert set(z.namelist())=={"sahab-command-center/sahab-command-center.php","sahab-command-center/assets.php","sahab-command-center/README.txt","sahab-command-center/sahab-intake.php"}
print(out/"sahab-command-center.zip")
