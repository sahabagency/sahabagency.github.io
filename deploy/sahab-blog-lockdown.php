<?php
/**
 * Plugin Name: Sahab Blog Lockdown
 * Description: Disable publication of blog posts, temporarily hide blog posts from public view, and move confirmed spam from the historical campaign to recoverable trash.
 * Version: 1.0.0
 */
defined('ABSPATH') || exit;
function sahab_blog_locked_status($data,$postarr){
 if(($data['post_type']??'')==='post' && in_array($data['post_status']??'', ['publish','future'],true))$data['post_status']='draft';
 return $data;
}
add_filter('wp_insert_post_data','sahab_blog_locked_status',PHP_INT_MAX,2);
add_filter('user_has_cap',function($allcaps){$allcaps['publish_posts']=false;return $allcaps;},PHP_INT_MAX);
add_action('init',function(){remove_action('publish_future_post','check_and_publish_future_post');},PHP_INT_MAX);
add_action('transition_post_status',function($new,$old,$post){
 if($post->post_type==='post'&&in_array($new,['publish','future'],true)&&$new!==$old)wp_update_post(['ID'=>$post->ID,'post_status'=>'draft']);
},PHP_INT_MAX,3);
add_action('pre_get_posts',function($q){
 if(is_admin()|| (defined('REST_REQUEST')&&REST_REQUEST))return;
 $type=$q->get('post_type');
 if($q->is_home()||$q->is_category()||$q->is_tag()||$q->is_author()||$q->is_singular('post')||$type==='post'){
  $q->set('post__in',[0]);return;
 }
 if(is_array($type)&&in_array('post',$type,true)){
  $type=array_values(array_diff($type,['post']));if($type)$q->set('post_type',$type);else $q->set('post__in',[0]);
 }
 if($q->is_search()&&(!$type||$type==='any')){
  $types=get_post_types(['exclude_from_search'=>false],'names');unset($types['post']);if($types)$q->set('post_type',array_values($types));else $q->set('post__in',[0]);
 }
},PHP_INT_MAX);
add_action('template_redirect',function(){if(is_singular('post')||is_home()||is_category()||is_tag()||is_author()){nocache_headers();status_header(404);wp_die('Blog temporarily unavailable.','',['response'=>404]);}},-99);
add_filter('rest_post_query',function($args){if(!current_user_can('manage_options'))$args['post__in']=[0];return $args;},PHP_INT_MAX);
add_filter('rest_pre_dispatch',function($result,$server,$req){
 if(!current_user_can('manage_options')&&preg_match('~^/wp/v2/posts(?:/|$)~',$req->get_route()))return new WP_Error('sahab_blog_locked','Blog is temporarily unavailable.',['status'=>404]);
 return $result;
},PHP_INT_MAX,3);
add_filter('wp_sitemaps_post_types',function($types){unset($types['post']);return $types;});
add_filter('wpseo_sitemap_exclude_post_type',function($exclude,$type){return $type==='post'?true:$exclude;},10,2);
add_filter('rank_math/sitemap/exclude_post_type',function($exclude,$type){return $type==='post'?true:$exclude;},10,2);
function sahab_blog_spam_match($title,$slug){
 return (bool)preg_match('~casino|cassino|casin[oò]?|kasyn|kasino|казино|ставк|ставок|букмек|slot|1xbet|1win|betify|vavada|interwetten|chicken[ -]road|gambling|sportsbet|sports betting|poker|카지노|apuest|sportwetten|azart|igrovye|betting|казин|การพนัน|博彩|betfair|pin[ .-]up|mostbet|bookmaker|plinko|crazy[ -]time|sweet[ -]bonanza|fortune[ -]tiger|monopoly[ -]live|evolution[ -]gaming|bgaming|aviator|big[ -]bass|fishing[ -]frenzy|gates[ -]of[ -]olympus|[a-z0-9]+bet\\b|bet[0-9]+|bahis|sázení|zakład|scommess|apost|flinko|플링코|onlyfans|glücksspiel|parimatch|париматч|jackpot|\\bRTP\\b|บาคาร่า|бонус~iu',$title.' '.$slug);
}
function sahab_blog_schedule(){
 if(!wp_next_scheduled('sahab_blog_cleanup_batch'))wp_schedule_single_event(time()+60,'sahab_blog_cleanup_batch');
}
function sahab_blog_cleanup(){
 if(get_option('sahab_blog_cleanup_complete')==='1')return;
 if(get_transient('sahab_blog_cleanup_lock')){sahab_blog_schedule();return;}
 set_transient('sahab_blog_cleanup_lock',1,5*MINUTE_IN_SECONDS);
 global $wpdb;
 $cursor=(int)get_option('sahab_blog_cleanup_cursor',0);
 // Only historical posts from the identified old administrator and campaign period.
 $rows=$wpdb->get_results($wpdb->prepare("SELECT ID,post_title,post_name FROM {$wpdb->posts} WHERE post_type='post' AND post_author=2 AND post_date >= %s AND post_date < %s AND post_status IN ('publish','future','draft','pending','private') AND ID > %d ORDER BY ID ASC LIMIT 50",'2025-07-01 00:00:00','2025-11-09 00:00:00',$cursor));
 $removed=0;$review=0;$processed=0;$start=microtime(true);
 foreach($rows as $row){
  if(microtime(true)-$start>15)break;
  if(sahab_blog_spam_match($row->post_title,$row->post_name)){
   // Do not permanently delete. Respect hosts configured with trash retention disabled.
   if(!defined('EMPTY_TRASH_DAYS')||EMPTY_TRASH_DAYS<=0){wp_update_post(['ID'=>$row->ID,'post_status'=>'draft']);$review++;}
   elseif(wp_trash_post($row->ID))$removed++;
   else {wp_update_post(['ID'=>$row->ID,'post_status'=>'draft']);$review++;}
  }else{wp_update_post(['ID'=>$row->ID,'post_status'=>'draft']);$review++;}
  $cursor=(int)$row->ID;$processed++;
 }
 update_option('sahab_blog_cleanup_cursor',$cursor,false);
 update_option('sahab_blog_cleanup_trashed',(int)get_option('sahab_blog_cleanup_trashed',0)+$removed,false);
 update_option('sahab_blog_cleanup_review',(int)get_option('sahab_blog_cleanup_review',0)+$review,false);
 if(count($rows)<50&&$processed===count($rows))update_option('sahab_blog_cleanup_complete','1',false);
 delete_transient('sahab_blog_cleanup_lock');
 if(get_option('sahab_blog_cleanup_complete')!=='1')sahab_blog_schedule();
}
add_action('sahab_blog_cleanup_batch','sahab_blog_cleanup');
register_activation_hook(__FILE__,function(){sahab_blog_cleanup();sahab_blog_schedule();});
register_deactivation_hook(__FILE__,function(){wp_clear_scheduled_hook('sahab_blog_cleanup_batch');delete_transient('sahab_blog_cleanup_lock');});
add_action('init',function(){if(get_option('sahab_blog_cleanup_complete')!=='1')sahab_blog_schedule();});
add_action('admin_menu',function(){
 add_management_page('Sahab Blog Security','Sahab Blog Security','manage_options','sahab-blog-security',function(){
  if(!current_user_can('manage_options'))wp_die('Forbidden');
  if(isset($_POST['sahab_cleanup_now'])){check_admin_referer('sahab_cleanup_now');sahab_blog_cleanup();}
  echo '<div class="wrap"><h1>Sahab Blog Security</h1><p>Blog publication is blocked for all normal WordPress publishing channels. Public blog views are hidden until review. Pages and products are not targeted.</p><p>Confirmed spam moved to trash: '.esc_html((string)get_option('sahab_blog_cleanup_trashed',0)).'</p><p>Uncertain or non-trashable records moved to draft for review: '.esc_html((string)get_option('sahab_blog_cleanup_review',0)).'</p><p>Historical scan: '.(get_option('sahab_blog_cleanup_complete')==='1'?'Complete':'In progress').'</p><form method="post">'.wp_nonce_field('sahab_cleanup_now','_wpnonce',true,false).'<button name="sahab_cleanup_now" value="1" class="button">Process next batch</button></form><p>Administrators who can disable plugins can bypass this protection. Rotate credentials and review server access separately.</p></div>';
 });
});
