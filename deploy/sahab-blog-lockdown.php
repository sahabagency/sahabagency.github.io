<?php
/**
 * Plugin Name: Sahab Blog Lockdown
 * Description: Disable blog publication and permanently purge blog posts only, including trash.
 * Version: 1.1.0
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

// Owner explicitly requested permanent deletion of ALL blog posts. Never target pages,
// products, orders, media attachments, custom post types, or users.
add_filter('wp_insert_post_empty_content',function($empty,$postarr){
 if(($postarr['post_type']??'')==='post' && empty($postarr['ID']))return true;
 return $empty;
},PHP_INT_MAX,2);
function sahab_blog_purge_schedule(){
 if(get_option('sahab_blog_purge_complete_v11')!=='1'&&!wp_next_scheduled('sahab_blog_purge_batch_v11'))wp_schedule_single_event(time()+30,'sahab_blog_purge_batch_v11');
}
function sahab_blog_purge(){
 global $wpdb;
 if(get_option('sahab_blog_purge_complete_v11')==='1')return;
 // Atomic option acquisition prevents overlapping deletion jobs.
 $lock='sahab_blog_purge_lock_v11';
 if(!add_option($lock,time(),'','no')){
  if((int)get_option($lock)>time()-300){sahab_blog_purge_schedule();return;}
  delete_option($lock);
  if(!add_option($lock,time(),'','no')){sahab_blog_purge_schedule();return;}
 }
 try{
  $ids=$wpdb->get_col("SELECT ID FROM {$wpdb->posts} WHERE post_type='post' ORDER BY ID ASC LIMIT 100");
  $count=0;$started=microtime(true);
  foreach($ids as $id){
   if(microtime(true)-$started>12)break;
   $post=get_post((int)$id);
   if(!$post||$post->post_type!=='post')continue;
   if(wp_delete_post($post->ID,true))$count++;
  }
  update_option('sahab_blog_purge_deleted_v11',(int)get_option('sahab_blog_purge_deleted_v11',0)+$count,false);
  $remaining=$wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='post'");
  if($remaining!==null){
   update_option('sahab_blog_purge_remaining_v11',(int)$remaining,false);
   if((int)$remaining===0)update_option('sahab_blog_purge_complete_v11','1',false);
  }
 }finally{delete_option($lock);}
 sahab_blog_purge_schedule();
}
add_action('sahab_blog_purge_batch_v11','sahab_blog_purge');
function sahab_blog_purge_boot(){
 wp_clear_scheduled_hook('sahab_blog_cleanup_batch');
 if(get_option('sahab_blog_purge_complete_v11')!=='1')sahab_blog_purge_schedule();
}
register_activation_hook(__FILE__,function(){sahab_blog_purge_boot();sahab_blog_purge();});
register_deactivation_hook(__FILE__,function(){wp_clear_scheduled_hook('sahab_blog_purge_batch_v11');delete_option('sahab_blog_purge_lock_v11');});
add_action('init','sahab_blog_purge_boot');
add_action('admin_menu',function(){
 add_management_page('Sahab Blog Security','Sahab Blog Security','manage_options','sahab-blog-security',function(){
  if(!current_user_can('manage_options'))wp_die('Forbidden');
  if(isset($_POST['sahab_cleanup_now'])){check_admin_referer('sahab_cleanup_now');sahab_blog_purge();}
  global $wpdb;
  $remaining=$wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='post'");
  echo '<div class="wrap"><h1>Sahab Blog Security</h1><p>Blog publication and new blog creation blocked. All blog posts, including trash, are targeted for permanent deletion; pages, products, orders, media and user accounts are excluded.</p><p>Deleted by this version: '.esc_html((string)get_option('sahab_blog_purge_deleted_v11',0)).'</p><p>Remaining blog posts: '.esc_html($remaining===null?'Unknown':(string)$remaining).'</p><p>Cleanup: '.($remaining!==null&&(int)$remaining===0?'Complete':'In progress').'</p><form method="post">'.wp_nonce_field('sahab_cleanup_now','_wpnonce',true,false).'<button name="sahab_cleanup_now" value="1" class="button">Process next batch</button></form><p>Administrators who can disable plugins or access the database directly can bypass this protection.</p></div>';
 });
});
