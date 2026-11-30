<?php
/**
 * Plugin Name: Sahab Site Sales QA
 * Description: Repairs verified legacy sales links without replacing Elementor layouts.
 * Version: 1.0.0
 */
defined('ABSPATH') || exit;
function sahab_sales_repair_markup($html,$widget=null){
 if(is_admin()||!is_string($html))return $html;
 $id=(int)get_queried_object_id();
 if(!in_array($id,[1551,1564,455],true))return $html;
 return preg_replace_callback('~<a\b([^>]*)>(.*?)</a>~is',function($m)use($id){
  $attrs=$m[1];$inner=$m[2];
  if(!preg_match('~\bhref\s*=\s*(["\'])(.*?)\1~is',$attrs,$href))return $m[0];
  $url=html_entity_decode($href[2],ENT_QUOTES,'UTF-8');
  $label=trim(preg_replace('/\s+/u',' ',html_entity_decode(wp_strip_all_tags($inner),ENT_QUOTES,'UTF-8')));
  if(in_array($id,[1551,1564],true)&&$url==='#'&&strcasecmp($label,'Signup Now')===0){
   $attrs=preg_replace('~\bhref\s*=\s*(["\'])#\1~i','href="'.esc_url(home_url('/contact-us/')).'"',$attrs,1);
   return '<a'.$attrs.'>'.$inner.'</a>';
  }
  if($id===455&&$label===''){
   $name='';
   if(stripos($url,'instagram.com/MOHAJAZEA')!==false)$name='Instagram';
   elseif(stripos($url,'linkedin.com/in/mohd-jazea-')!==false)$name='LinkedIn';
   elseif(stripos($url,'mailto:')===0)$name='Email';
   elseif(stripos($url,'api.whatsapp.com/send')!==false)$name='WhatsApp';
   if($name){if(stripos($attrs,'aria-label=')===false)$attrs.=' aria-label="'.esc_attr($name).'"';return '<a'.$attrs.'>'.$inner.'<span class="screen-reader-text" style="position:absolute;width:1px;height:1px;padding:0;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0">'.esc_html($name).'</span></a>';}
  }
  return $m[0];
 },$html)??$html;
}
add_filter('elementor/widget/render_content','sahab_sales_repair_markup',100,2);
add_filter('the_content','sahab_sales_repair_markup',1000);
add_action('template_redirect',function(){
 // The old demo homepage contains placeholder team identities and Lorem ipsum.
 if(is_page(2283)&&!is_preview()){wp_safe_redirect(home_url('/'),302);exit;}
});
