<?php
/**
 * Plugin Name: Sahab Services Catalog
 * Description: Provision the approved virtual-service catalog as WooCommerce drafts and expose a private readiness checklist.
 * Version: 1.0.0
 */
defined('ABSPATH') || exit;
function sahab_catalog_items(){
 return [
 ['audit','مراجعة المتجر وأولويات التحسين | Store Review',349,'مراجعة متجر واحد حتى خمس صفحات، وتقرير موثق و10 توصيات مرتبة. لا تشمل تنفيذ التعديلات أو شراءً مدفوعًا.'],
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
