<?php
/**
 * Plugin Name: Sahab Services Catalog
 * Description: Provision the approved virtual-service catalog as WooCommerce drafts and expose a private readiness checklist.
 * Version: 1.2.0
 */
defined('ABSPATH') || exit;
function sahab_catalog_items(){
 return [
 ['audit','مراجعة المتجر وأولويات التحسين | Store Review',349,'مراجعة ثلاث صفحات على الجوال، وتقرير بخمسة عوائق موثقة وتوصيات مرتبة. لا تشمل تنفيذ التعديلات أو شراءً مدفوعًا.'],
 ['descriptions','وصف 10 منتجات | Product Descriptions',249,'كتابة وصف 10 منتجات باللغة العربية أو الإنجليزية، بناءً على معلومات المنتجات المعتمدة.'],
 ['scripts','5 سكربتات فيديو | Video Scripts',249,'خمسة نصوص فيديو قصيرة مع الهوك والرسالة والدعوة للإجراء؛ لا تشمل التصوير أو المونتاج.'],
 ['landing','نص صفحة هبوط | Landing Page Copy',449,'كتابة نص صفحة هبوط واحدة؛ لا تشمل البرمجة أو الاستضافة أو الإنفاق الإعلاني.'],
 ['ads','12 نص إعلان | Ad Copy',299,'اثنا عشر نصًا إعلانيًا مبنيًا على موجز النشاط والمنتج؛ لا تشمل إدارة الحملات أو ميزانيتها.'],
 ['cart','رسائل استعادة السلات | Cart Recovery Copy',299,'صياغة رسائل متابعة السلات المتروكة؛ لا تشمل الربط التقني أو إرسال الرسائل.']
 ];
}
function sahab_catalog_provision(){
 if(!class_exists('WC_Product_Simple')||!function_exists('wc_get_product_id_by_sku'))return;
 if(get_option('sahab_catalog_provisioned_v1')==='1')return;
 $out=[];
 foreach(sahab_catalog_items() as $item){
  [$key,$title,$price,$desc]=$item;$sku='sahab-service-'.$key;
  try{
   $id=wc_get_product_id_by_sku($sku);
   if($id){$out[$key]=['id'=>$id,'result'=>'existing'];continue;}
   $p=null;
   if($key==='audit'){
    $old=wc_get_product(16994);
    if($old && $old->is_type('simple') && $old->get_status()==='draft' && $old->get_name()===$title && !$old->get_sku())$p=$old;
    else if($old){$out[$key]=['result'=>'review_existing_product'];continue;}
   }
   if(!$p){
    $p=new WC_Product_Simple();$p->set_name($title);$p->set_description($desc);$p->set_short_description($desc);
   }
   $p->set_status('draft');$p->set_sku($sku);$p->set_virtual(true);$p->set_downloadable(false);
   $p->set_regular_price((string)$price);$p->set_price((string)$price);
   $p->set_manage_stock(false);$p->set_sold_individually(true);$p->set_catalog_visibility('hidden');
   $p->update_meta_data('_sahab_expected_currency','SAR');
   $id=$p->save();
   $verify=wc_get_product($id);
   $ok=$verify && $verify->is_virtual() && $verify->get_status()==='draft' && (float)$verify->get_regular_price()===(float)$price && $verify->get_sku()===$sku;
   $out[$key]=['id'=>$id,'result'=>$ok?'verified_draft':'review'];
  }catch(Throwable $e){$out[$key]=['result'=>'error'];}
 }
 update_option('sahab_catalog_results_v1',$out,false);
 if(count($out)===6 && !array_filter($out,fn($x)=>!in_array($x['result'],['existing','verified_draft'],true)))update_option('sahab_catalog_provisioned_v1','1',false);
}
register_activation_hook(__FILE__,'sahab_catalog_provision');
add_action('admin_init',function(){if(current_user_can('manage_woocommerce'))sahab_catalog_provision();});
add_action('admin_menu',function(){
 add_management_page('Sahab Services QA','Sahab Services QA','manage_woocommerce','sahab-services-qa',function(){
  if(!current_user_can('manage_woocommerce'))wp_die('Forbidden');
  echo '<div class="wrap"><h1>Sahab Services — QA</h1><p>Draft catalog, not a commercial launch. Do not publish or disable coming-soon mode until a complete sandbox checkout and verified fulfillment.</p>';
  if(!function_exists('WC')){echo '<p>WooCommerce unavailable.</p></div>';return;}
  echo '<p>Store currency: '.esc_html(get_woocommerce_currency()).' (target SAR)</p><p>Coming soon: '.esc_html((string)get_option('woocommerce_coming_soon','unknown')).'</p>';
  $g=WC()->payment_gateways()->payment_gateways();
  $stripe=$g['stripe']??null;
  echo '<p>Stripe gateway: '.($stripe?'installed':'missing').'</p>';
  if($stripe){echo '<p>Gateway enabled: '.esc_html((string)$stripe->enabled).' | Test mode: '.esc_html((string)$stripe->get_option('testmode','unknown')).'</p>';}
  echo '<table class="widefat"><thead><tr><th>Service</th><th>SKU</th><th>Expected SAR</th><th>Current</th></tr></thead><tbody>';
  foreach(sahab_catalog_items() as [$key,$title,$price,$desc]){
   $id=wc_get_product_id_by_sku('sahab-service-'.$key);$p=$id?wc_get_product($id):null;
   echo '<tr><td>'.esc_html($title).'</td><td>'.esc_html('sahab-service-'.$key).'</td><td>'.esc_html((string)$price).'</td><td>'.($p?esc_html($p->get_status().' | '.$p->get_regular_price().' | '.($p->is_virtual()?'virtual':'physical')).' <a href="'.esc_url(get_edit_post_link($id)).'">Edit</a>':'Missing / review').'</td></tr>';
  }
  echo '</tbody></table><p>Do not paste secret keys into support messages or source code. Payment gateway settings remain unchanged by this plugin.</p></div>';
 });
});

/* Private, non-sensitive readiness snapshot for the owner. Never include credentials,
 * customer/order data, payment URLs or raw gateway settings. No settings are changed. */
function sahab_services_snapshot(){
 if(!function_exists('WC')||!function_exists('wc_get_product'))return;
 try{
  $g=WC()->payment_gateways()->payment_gateways();$stripe=$g['stripe']??null;
  $data=['utc'=>gmdate('c'),'currency'=>get_woocommerce_currency(),'coming_soon'=>(string)get_option('woocommerce_coming_soon','unknown'),'stripe_installed'=>(bool)$stripe,'stripe_enabled'=>$stripe?(string)$stripe->enabled:'no','stripe_testmode'=>$stripe?(string)$stripe->get_option('testmode','unknown'):'unknown','products'=>[],'pages'=>[],'private_checkout_qa'=>sahab_private_checkout_state()];
  foreach(['shop','cart','checkout','myaccount'] as $page){$id=wc_get_page_id($page);$data['pages'][$page]=['id'=>$id,'status'=>$id>0?get_post_status($id):'missing'];}
  foreach(sahab_catalog_items() as [$key,$title,$price,$desc]){
   $id=wc_get_product_id_by_sku('sahab-service-'.$key);$p=$id?wc_get_product($id):null;
   $data['products'][$key]=['id'=>$id,'status'=>$p?$p->get_status():'missing','amount'=>$p?$p->get_regular_price():null,'virtual'=>$p?(bool)$p->is_virtual():false,'expected'=>$price];
  }
  $id=(int)get_option('sahab_services_snapshot_page_v1',0);
  if($id){$old=get_post($id);if(!$old||$old->post_type!=='page'||$old->post_status!=='private'||$old->post_name!=='sahab-private-commerce-readiness')return;}
  $body='<!-- wp:heading --><h2 class="wp-block-heading">Internal commerce readiness — no customer information</h2><!-- /wp:heading --><!-- wp:paragraph --><p>Read-only snapshot. No payment or store settings changed.</p><!-- /wp:paragraph --><!-- wp:code --><pre class="wp-block-code"><code>'.esc_html(wp_json_encode($data,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE)).'</code></pre><!-- /wp:code -->';
  $payload=['post_type'=>'page','post_status'=>'private','post_title'=>'Sahab Commerce Readiness — Internal','post_name'=>'sahab-private-commerce-readiness','post_content'=>$body,'comment_status'=>'closed','ping_status'=>'closed'];
  if($id)$payload['ID']=$id;
  $saved=wp_insert_post($payload,true);
  if(!is_wp_error($saved)&&$saved)update_option('sahab_services_snapshot_page_v1',(int)$saved,false);
 }catch(Throwable $e){/* Fail closed; do not log gateway data. */}
}
register_activation_hook(__FILE__,'sahab_services_snapshot');
add_action('admin_init',function(){
 if(!current_user_can('manage_options')||get_transient('sahab_services_snapshot_throttle'))return;
 set_transient('sahab_services_snapshot_throttle',1,300);
 sahab_services_snapshot();
});
add_action('template_redirect',function(){
 if(is_page((int)get_option('sahab_services_snapshot_page_v1',0))&&get_option('sahab_services_snapshot_page_v1',0)&&!current_user_can('manage_options')){status_header(404);nocache_headers();wp_die('Not found','',['response'=>404]);}
});

/* Keep sandbox orders isolated from production; never expose credentials or order keys in snapshots. */
function sahab_private_checkout_state(){
 $s=get_option('woocommerce_stripe_settings',[]);
 $pk=is_array($s)?(string)($s['test_publishable_key']??''):'';
 $sk=is_array($s)?(string)($s['test_secret_key']??''):'';
 $order_id=(int)get_option('sahab_private_qa_order_v1',0);
 $order=$order_id&&function_exists('wc_get_order')?wc_get_order($order_id):false;
 return ['testmode'=>is_array($s)?($s['testmode']??'unknown'):'unknown',
 'enabled'=>is_array($s)?($s['enabled']??'unknown'):'unknown',
 'test_publishable_key_present'=>strpos($pk,'pk_test_')===0,
 'test_api_key_present'=>strpos($sk,'sk_test_')===0||strpos($sk,'rk_test_')===0,
 'guard_active'=>get_option('sahab_private_qa_guard_v1')==='1',
 'order_id'=>$order&&$order->get_meta('_sahab_private_qa')==='yes'?$order_id:0,
 'order_status'=>$order&&$order->get_meta('_sahab_private_qa')==='yes'?$order->get_status():'not_created',
 'paid'=>$order&&$order->get_meta('_sahab_private_qa')==='yes'?(bool)$order->is_paid():false,
 'note'=>(string)get_option('sahab_private_qa_note_v1','not_started')];
}
function sahab_private_checkout_prepare(){
 if(!current_user_can('manage_options')||!current_user_can('manage_woocommerce')||!function_exists('wc_create_order'))return;
 if(!add_option('sahab_private_qa_lock_v1',time(),'','no')){
  if((int)get_option('sahab_private_qa_lock_v1')>time()-300)return;
  delete_option('sahab_private_qa_lock_v1');
  if(!add_option('sahab_private_qa_lock_v1',time(),'','no'))return;
 }
 try{
  $state=sahab_private_checkout_state();
  if($state['order_id'])return;
  $note='';
  if(get_option('woocommerce_coming_soon')!=='yes')$note='store_not_private';
  elseif(get_woocommerce_currency()!=='SAR')$note='currency_mismatch';
  elseif($state['testmode']!=='yes')$note='stripe_not_in_test_mode';
  elseif($state['enabled']!=='no'&& !$state['guard_active'])$note='gateway_already_enabled_outside_qa';
  elseif(!$state['test_publishable_key_present']||!$state['test_api_key_present'])$note='test_credentials_missing_or_not_accessible';
  $p=wc_get_product(wc_get_product_id_by_sku('sahab-service-audit'));
  if(!$note&&(!$p||$p->get_status()!=='draft'||!$p->is_virtual()||(float)$p->get_regular_price()!==349.0))$note='catalog_validation_failed';
  if($note){update_option('sahab_private_qa_note_v1',$note,false);return;}
  // Activate isolation before enabling the test gateway. Existing live settings remain untouched.
  update_option('sahab_private_qa_guard_v1','1',false);
  $settings=get_option('woocommerce_stripe_settings',[]);
  if(!is_array($settings)||($settings['testmode']??'')!=='yes')throw new RuntimeException('mode_changed');
  $settings['enabled']='yes';
  update_option('woocommerce_stripe_settings',$settings);
  $order=wc_create_order(['customer_id'=>get_current_user_id(),'created_via'=>'sahab_private_qa','status'=>'pending']);
  if(is_wp_error($order))throw new RuntimeException('order_creation_failed');
  $order->update_meta_data('_sahab_private_qa','yes');
  $order->set_currency('SAR');
  $order->set_billing_first_name('Sahab');
  $order->set_billing_last_name('Sandbox QA');
  $order->set_billing_email('qa@example.invalid');
  $order->set_billing_country('SA');
  $order->set_payment_method('stripe');
  $order->add_product($p,1);
  $order->calculate_totals(false);
  $order->save();
  update_option('sahab_private_qa_order_v1',$order->get_id(),false);
  update_option('sahab_private_qa_note_v1','admin_test_order_created',false);
 }catch(Throwable $e){update_option('sahab_private_qa_note_v1','preparation_failed_review_required',false);}
 finally{delete_option('sahab_private_qa_lock_v1');}
}
add_filter('woocommerce_available_payment_gateways',function($gateways){
 if(get_option('sahab_private_qa_guard_v1')!=='1')return $gateways;
 $settings=get_option('woocommerce_stripe_settings',[]);
 // Fail closed if mode changes or an unauthenticated customer attempts payment.
 if(!current_user_can('manage_options')||!current_user_can('manage_woocommerce')||($settings['testmode']??'')!=='yes'){
  foreach(array_keys($gateways) as $id)if(strpos($id,'stripe')===0)unset($gateways[$id]);
  return $gateways;
 }
 return $gateways;
},PHP_INT_MAX);
add_action('template_redirect',function(){
 if(!function_exists('is_checkout_pay_page')||!is_checkout_pay_page())return;
 $id=absint(get_query_var('order-pay'));
 $o=$id&&function_exists('wc_get_order')?wc_get_order($id):false;
 if(!$o||$o->get_meta('_sahab_private_qa')!=='yes')return;
 nocache_headers();
 if(!current_user_can('manage_options')||!current_user_can('manage_woocommerce')||$o->get_customer_id()!==get_current_user_id())wp_die('Not found','',['response'=>404]);
 $s=get_option('woocommerce_stripe_settings',[]);
 if(($s['testmode']??'')!=='yes'||get_option('sahab_private_qa_guard_v1')!=='1')wp_die('Sandbox payment unavailable.','',['response'=>503]);
},-90);
add_filter('woocommerce_email_classes',function($emails){
 foreach($emails as $email){
  if(!is_object($email)||empty($email->id))continue;
  add_filter('woocommerce_email_enabled_'.$email->id,function($enabled,$object){
   if(is_object($object)&&method_exists($object,'get_meta')&&($object->get_meta('_sahab_private_qa')==='yes'||(method_exists($object,'get_created_via')&&$object->get_created_via()==='sahab_private_qa')))return false;
   return $enabled;
  },10,2);
 }
 return $emails;
});
add_action('admin_init',function(){
 if(!current_user_can('manage_options')||!current_user_can('manage_woocommerce'))return;
 if(get_option('sahab_private_qa_auto_attempt_v1')==='1')return;
 update_option('sahab_private_qa_auto_attempt_v1','1',false);
 sahab_private_checkout_prepare();
 sahab_services_snapshot();
});
add_action('admin_menu',function(){
 add_management_page('Sahab Private Checkout','Sahab Private Checkout','manage_options','sahab-private-checkout',function(){
  if(!current_user_can('manage_options')||!current_user_can('manage_woocommerce'))wp_die('Forbidden');
  if(isset($_POST['sahab_prepare_qa'])){check_admin_referer('sahab_prepare_qa');sahab_private_checkout_prepare();sahab_services_snapshot();}
  $s=sahab_private_checkout_state();
  echo '<div class="wrap"><h1>Sahab Private Checkout QA</h1><p>Test only. Public store remains closed; no customer payments or emails. Never enter live card details.</p><pre>'.esc_html(wp_json_encode($s,JSON_PRETTY_PRINT)).'</pre>';
  $order=$s['order_id']?wc_get_order($s['order_id']):false;
  if($order&&$order->get_customer_id()===get_current_user_id()&&!$order->is_paid()&&$s['guard_active']&&$s['testmode']==='yes'){
   echo '<p><a class="button button-primary" href="'.esc_url($order->get_checkout_payment_url()).'">Open private WooCommerce test checkout</a></p>';
  }
  echo '<form method="post">'.wp_nonce_field('sahab_prepare_qa','_wpnonce',true,false).'<button class="button" name="sahab_prepare_qa" value="1">Prepare / retry sandbox order</button></form><p>Do not switch to live mode until webhook, payment, delivery, cancellation and refund tests have passed. Test orders are excluded from customer communications.</p></div>';
 });
});
