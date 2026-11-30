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
        data=html.encode("utf-8")
    payload[name]=base64.b64encode(data).decode("ascii")
php="""<?php
/**
 * Plugin Name: Sahab Command Center
 * Description: Private administrator-only Command Center served on the same WordPress origin.
 * Version: 1.1.0
 * Requires PHP: 7.4
 */
defined('ABSPATH') || exit;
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
    echo $bytes; exit;
}, -100);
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
    for name,data in [("sahab-command-center.php",php),("assets.php",assets_php),("README.txt",readme)]:
        z.writestr("sahab-command-center/"+name,data)
with zipfile.ZipFile(out/"sahab-command-center.zip") as z:
    assert z.testzip() is None
    assert set(z.namelist())=={"sahab-command-center/sahab-command-center.php","sahab-command-center/assets.php","sahab-command-center/README.txt"}
print(out/"sahab-command-center.zip")
