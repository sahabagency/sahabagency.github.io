<?php
defined('ABSPATH') || exit;
function sahab_intake_catalog() {
 return [
 'audit'=>['service','تدقيق رحلة الشراء',349],
 'descriptions'=>['service','وصف 10 منتجات',249],
 'scripts'=>['service','5 سكربتات فيديو',249],
 'landing'=>['service','نص صفحة هبوط',449],
 'ads'=>['service','12 نص إعلان',299],
 'cart'=>['service','استعادة السلة',299],
 'hub'=>['hub','Sahab AI Hub — Early access',0],
 'nida'=>['nida','Sahab Nida — Restaurant pilot',0],
 ];
}
function sahab_intake_table(){global $wpdb;return $wpdb->prefix.'sahab_intake_v1';}
function sahab_intake_install(){
 global $wpdb;require_once ABSPATH.'wp-admin/includes/upgrade.php';
 $table=sahab_intake_table();$collate=$wpdb->get_charset_collate();
 dbDelta("CREATE TABLE $table (
 id bigint(20) unsigned NOT NULL AUTO_INCREMENT,
 ref char(36) NOT NULL,
 offer varchar(32) NOT NULL,
 email varchar(254) NOT NULL,
 business varchar(160) NOT NULL,
 brief text NOT NULL,
 state varchar(24) NOT NULL DEFAULT 'new',
 created datetime NOT NULL,
 PRIMARY KEY  (id),
 UNIQUE KEY ref (ref),
 KEY state (state)
 ) $collate;");
 if($wpdb->get_var($wpdb->prepare('SHOW TABLES LIKE %s',$wpdb->esc_like($table)))===$table)update_option('sahab_intake_schema','1',false);
}
add_action('admin_init',function(){if(current_user_can('manage_options')&&get_option('sahab_intake_schema')!=='1')sahab_intake_install();});
register_activation_hook(__DIR__.'/sahab-command-center.php','sahab_intake_install');
add_shortcode('sahab_intake',function($atts){
 $a=shortcode_atts(['kind'=>'service'],$atts);$kind=$a['kind'];if(!in_array($kind,['service','hub','nida'],true))return '';
 $cat=sahab_intake_catalog();$items='';
 foreach($cat as $key=>$item)if($item[0]===$kind)$items.='<option value="'.esc_attr($key).'">'.esc_html($item[1].($item[2]?' — '.$item[2].' SAR':'')).'</option>';
 $receipt=isset($_GET['sahab_received'])&&is_string($_GET['sahab_received'])?sanitize_text_field(wp_unslash($_GET['sahab_received'])):'';
 $message=$receipt==='1'?'<p role="status" style="color:#166534">تم إرسال طلبك. Talebiniz alındı. Request received.</p>':($receipt==='error'?'<p role="alert">تعذر تسجيل الطلب؛ حاول مرة أخرى أو راسل hello@sahab.agency.</p>':'');
 return '<section dir="auto" style="max-width:680px;margin:32px auto;padding:24px;border:1px solid #ddd;border-radius:16px;color:#182b38;background:#fff"><h2>طلب خدمة أو تجربة | Request</h2>'.$message.'<form method="post" action="'.esc_url(admin_url('admin-post.php')).'"><input type="hidden" name="action" value="sahab_submit_intake"><input type="hidden" name="kind" value="'.esc_attr($kind).'">'.wp_nonce_field('sahab_intake_'.$kind,'sahab_nonce',true,false).'<p><label>الخدمة / Service<br><select name="offer" required style="width:100%;padding:10px">'.$items.'</select></label></p><p><label>اسم النشاط / Business / İşletme<br><input type="text" name="business" required maxlength="160" autocomplete="organization" style="width:100%;padding:10px"></label></p><p><label>البريد / Email / E-posta<br><input type="email" name="email" required maxlength="254" autocomplete="email" style="width:100%;padding:10px"></label></p><p><label>المطلوب / Details / Talep<br><textarea name="brief" rows="4" maxlength="1800" required style="width:100%;padding:10px"></textarea></label></p><div style="position:absolute;left:-9999px" aria-hidden="true"><label>Leave blank<input name="website_confirm" tabindex="-1" autocomplete="off"></label></div><p><label><input type="checkbox" name="consent" value="1" required> أوافق على حفظ المعلومات والتواصل معي بشأن هذا الطلب فقط / I consent to contact about this request only / Talebimle ilgili iletişime onay veriyorum.</label></p><p><a href="'.esc_url(get_privacy_policy_url()?:home_url('/privacy-policy/')).'">سياسة الخصوصية / Privacy policy</a> · لا ترسل معلومات حساسة. لا يتم تحصيل أي مبلغ الآن.</p><button type="submit" style="padding:12px 24px;border:0;border-radius:8px;background:#183e45;color:white">إرسال الطلب / Submit / Gönder</button></form></section>';
});
function sahab_intake_post(){
 if(($_SERVER['REQUEST_METHOD']??'')!=='POST')wp_die('Method not allowed','',['response'=>405]);
 $get=function($k){return isset($_POST[$k])&&is_string($_POST[$k])?wp_unslash($_POST[$k]):'';};
 $kind=sanitize_key($get('kind'));$paths=['service'=>'/ai-services/','hub'=>'/ai-hub/','nida'=>'/nida/'];
 if(!isset($paths[$kind]))wp_die('Invalid request','',['response'=>400]);
 $redirect=function($ok)use($paths,$kind){wp_safe_redirect(add_query_arg('sahab_received',$ok?'1':'error',home_url($paths[$kind])),303);exit;};
 if(!wp_verify_nonce($get('sahab_nonce'),'sahab_intake_'.$kind)||$get('website_confirm')!==''||$get('consent')!=='1')$redirect(false);
 $catalog=sahab_intake_catalog();$offer=sanitize_key($get('offer'));$email=sanitize_email($get('email'));$business=sanitize_text_field($get('business'));$brief=sanitize_textarea_field($get('brief'));
 if(!isset($catalog[$offer])||$catalog[$offer][0]!==$kind||!is_email($email)||strlen($email)>254||$business===''||strlen($business)>640||$brief===''||strlen($brief)>7200)$redirect(false);
 if(get_option('sahab_intake_schema')!=='1')$redirect(false);
 $fingerprint='sahab_req_'.substr(hash_hmac('sha256',strtolower($email).'|'.($_SERVER['REMOTE_ADDR']??''),wp_salt('nonce')),0,32);
 if((int)get_transient($fingerprint)>=3)$redirect(false);
 set_transient($fingerprint,(int)get_transient($fingerprint)+1,HOUR_IN_SECONDS);
 global $wpdb;$ref=wp_generate_uuid4();
 $ok=$wpdb->insert(sahab_intake_table(),['ref'=>$ref,'offer'=>$offer,'email'=>$email,'business'=>$business,'brief'=>$brief,'state'=>'new','created'=>gmdate('Y-m-d H:i:s')],['%s','%s','%s','%s','%s','%s','%s']);
 $redirect($ok===1);
}
add_action('admin_post_nopriv_sahab_submit_intake','sahab_intake_post');
add_action('admin_post_sahab_submit_intake','sahab_intake_post');
add_action('admin_menu',function(){add_menu_page('Sahab Requests','Sahab Requests','manage_options','sahab-requests','sahab_intake_admin','dashicons-feedback',58);});
function sahab_intake_admin(){
 if(!current_user_can('manage_options'))wp_die('Forbidden','',['response'=>403]);
 global $wpdb;$table=sahab_intake_table();$cat=sahab_intake_catalog();
 if(isset($_POST['sahab_state_nonce'])){
 check_admin_referer('sahab_state','sahab_state_nonce');
 $id=isset($_POST['id'])&&is_scalar($_POST['id'])?absint($_POST['id']):0;
 $state=isset($_POST['state'])&&is_string($_POST['state'])?sanitize_key(wp_unslash($_POST['state'])):'';
 if($id&&in_array($state,['new','reviewed','accepted','closed'],true))$wpdb->update($table,['state'=>$state],['id'=>$id],['%s'],['%d']);
 }
 echo '<div class="wrap"><h1>Sahab Requests — الطلبات</h1><p>طلبات فعلية من النماذج العامة. لا تعني دفعًا أو اشتراكًا. مراجعة الطلبات وتحديد الخطوة التالية مسؤولية الإدارة.</p>';
 if(get_option('sahab_intake_schema')!=='1'){echo '<p>Database setup incomplete.</p></div>';return;}
 $page=isset($_GET['paged'])&&is_scalar($_GET['paged'])?max(1,absint($_GET['paged'])):1;$offset=($page-1)*50;
 $rows=$wpdb->get_results($wpdb->prepare("SELECT id,ref,offer,email,business,brief,state,created FROM $table ORDER BY id DESC LIMIT %d OFFSET %d",50,$offset));
 echo '<table class="widefat striped"><thead><tr><th>Request</th><th>Contact</th><th>Details</th><th>Status</th></tr></thead><tbody>';
 foreach($rows as $r){echo '<tr><td>'.esc_html($cat[$r->offer][1]??$r->offer).'<br>'.esc_html($r->created).' UTC<br>'.esc_html($r->ref).'</td><td>'.esc_html($r->business).'<br>'.esc_html($r->email).'</td><td style="white-space:pre-wrap;overflow-wrap:anywhere;max-width:420px">'.esc_html($r->brief).'</td><td><form method="post">'.wp_nonce_field('sahab_state','sahab_state_nonce',true,false).'<input type="hidden" name="id" value="'.esc_attr($r->id).'"><select name="state">';foreach(['new','reviewed','accepted','closed']as $state)echo '<option '.selected($r->state,$state,false).'>'.esc_html($state).'</option>';echo '</select><button class="button">Save</button></form></td></tr>';}
 echo '</tbody></table><p><a href="'.esc_url(add_query_arg(['page'=>'sahab-requests','paged'=>max(1,$page-1)],admin_url('admin.php'))).'">Previous</a> | <a href="'.esc_url(add_query_arg(['page'=>'sahab-requests','paged'=>$page+1],admin_url('admin.php'))).'">Next</a></p></div>';
}
