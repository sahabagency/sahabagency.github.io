import os, hashlib, secrets, hmac, io
from datetime import datetime, timezone, timedelta
from functools import wraps
from flask import Flask, request, session, redirect, url_for, abort, jsonify, render_template_string, send_file, g
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import UniqueConstraint, update
from werkzeug.security import generate_password_hash, check_password_hash
import qrcode

db=SQLAlchemy()
class Tenant(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    name=db.Column(db.String(160),nullable=False)
    enabled=db.Column(db.Boolean,default=True,nullable=False)
class User(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    tenant_id=db.Column(db.Integer,db.ForeignKey("tenant.id"),nullable=True,index=True)
    email=db.Column(db.String(254),unique=True,nullable=False)
    password=db.Column(db.String(256),nullable=False)
    role=db.Column(db.String(24),nullable=False)
    enabled=db.Column(db.Boolean,default=True,nullable=False)
class Ticket(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    tenant_id=db.Column(db.Integer,db.ForeignKey("tenant.id"),nullable=False,index=True)
    label=db.Column(db.String(40),nullable=False)
    token_hash=db.Column(db.String(64),unique=True,nullable=False,index=True)
    status=db.Column(db.String(20),nullable=False,default="preparing")
    created_at=db.Column(db.DateTime(timezone=True),nullable=False,default=lambda:datetime.now(timezone.utc))
class LoginLimit(db.Model):
    key=db.Column(db.String(64),primary_key=True)
    count=db.Column(db.Integer,nullable=False)
    window=db.Column(db.Integer,nullable=False)

STYLE="""<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
*{box-sizing:border-box}body{font-family:system-ui,sans-serif;background:#f4f5f1;color:#172721;margin:0}header{padding:20px 5%;background:#103c36;color:white;display:flex;align-items:center;justify-content:space-between;gap:12px}main{max-width:1000px;margin:28px auto;padding:0 16px}section{background:white;border:1px solid #dde3dd;border-radius:16px;padding:20px;margin:14px 0}h1{font-size:clamp(24px,4vw,36px)}a{color:#075e54}input,button,select{font:inherit;padding:12px;border-radius:9px;border:1px solid #b8c5bf;max-width:100%}input{width:100%;margin:6px 0 14px}button{background:#105a4e;color:white;border:0;cursor:pointer}button:focus,a:focus,input:focus{outline:3px solid #d4a44e}small{color:#49645b}.tickets{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}.ticket{border:1px solid #d6e0da;padding:16px;border-radius:12px}.status{font-size:24px;font-weight:700}.notice{padding:12px;background:#e5efe9;border-radius:10px}header a{color:white}header form{margin:0}img{max-width:100%;height:auto}label{display:block}table{width:100%;border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid #ddd;text-align:start}</style>"""
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def page(title, body, **ctx):
    return render_template_string('<!doctype html><html lang="ar" dir="rtl"><head><title>'+title+' | Sahab Nida</title>'+STYLE+'</head><body><header><strong>SAHAB NIDA</strong>{% if g.user %}<form method="post" action="/logout"><input type="hidden" name="csrf" value="{{ csrf() }}"><button>خروج / Çıkış</button></form>{% else %}<a href="/login">دخول / Giriş</a>{% endif %}</header><main>'+body+'</main></body></html>',**ctx)
def create_app(config=None):
    app=Flask(__name__)
    production=os.getenv("APP_ENV")=="production"
    secret=os.getenv("SESSION_SECRET")
    database=os.getenv("DATABASE_URL")
    if production and (not secret or len(secret)<32 or not database or database.startswith("sqlite")):
        raise RuntimeError("Production requires SESSION_SECRET (32+ characters) and external database")
    if database and database.startswith("postgres://"): database=database.replace("postgres://","postgresql+psycopg://",1)
    elif database and database.startswith("postgresql://"): database=database.replace("postgresql://","postgresql+psycopg://",1)
    app.config.update(SECRET_KEY=secret or secrets.token_hex(32),SQLALCHEMY_DATABASE_URI=database or "sqlite:///nida-dev.sqlite3",SQLALCHEMY_TRACK_MODIFICATIONS=False,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SECURE=production,SESSION_COOKIE_SAMESITE="Lax",MAX_CONTENT_LENGTH=16384)
    if config: app.config.update(config)
    db.init_app(app)
    def csrf():
        if "csrf" not in session: session["csrf"]=secrets.token_hex(32)
        return session["csrf"]
    app.jinja_env.globals["csrf"]=csrf
    @app.before_request
    def guard():
        g.user=None
        if session.get("uid"):
            u=db.session.get(User,session["uid"])
            if u and u.enabled and (u.role=="platform_admin" or (u.tenant_id and (t:=db.session.get(Tenant,u.tenant_id)) and t.enabled)):g.user=u
            else:session.clear()
        if request.method=="POST":
            if not session.get("csrf") or not hmac.compare_digest(session["csrf"],request.form.get("csrf","")):abort(403)
    @app.after_request
    def headers(r):
        r.headers["Cache-Control"]="no-store"
        r.headers["X-Content-Type-Options"]="nosniff"
        r.headers["X-Frame-Options"]="DENY"
        r.headers["Referrer-Policy"]="no-referrer"
        r.headers["X-Robots-Tag"]="noindex, nofollow"
        r.headers["Content-Security-Policy"]="default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
        if production:r.headers["Strict-Transport-Security"]="max-age=31536000"
        return r
    def roles(*allowed):
        def deco(f):
            @wraps(f)
            def inner(*args,**kwargs):
                if not g.user:return redirect(url_for("login"))
                if g.user.role not in allowed:abort(403)
                return f(*args,**kwargs)
            return inner
        return deco
    def login_limit(email):
        import time
        # Bound per normalized login and client IP. Do not trust forwarded headers.
        now=int(time.time());window=now//900
        keys=[digest("login:"+email),digest("ip:"+(request.remote_addr or ""))]
        for key in keys:
            row=db.session.get(LoginLimit,key)
            if row and row.window==window and row.count>=10:return False
        for key in keys:
            row=db.session.get(LoginLimit,key)
            if not row:db.session.add(LoginLimit(key=key,count=1,window=window))
            elif row.window!=window:row.count=1;row.window=window
            else:row.count+=1
        try:db.session.commit()
        except Exception:db.session.rollback();return False
        return True
    @app.get("/")
    def home():
        if g.user:return redirect(url_for("admin" if g.user.role=="platform_admin" else "dashboard"))
        return page("نداء سحاب",'<section><h1>نداء سحاب · Sahab Nida</h1><p>نظام تجريبي لإدارة انتظار الطلبات في المطاعم. يصدر الكاشير رابط متابعة خاصًا للضيف، ويحدّث المطبخ الجاهزية، ويتابع الضيف الطلب على هاتفه.</p><p>التجربة بإدارة سحاب فقط. لا توجد اشتراكات مدفوعة أو إشعارات في الخلفية حتى الآن.</p><a href="/login">دخول فريق المطعم / Restoran girişi</a></section><section><h2>الأسئلة الشائعة</h2><p><strong>هل يحتاج الضيف تطبيقًا؟</strong> لا، صفحة متابعة في المتصفح.</p><p><strong>هل يصل التنبيه والشاشة مغلقة؟</strong> لا نضمن ذلك؛ تتحدث الصفحة تلقائيًا أثناء فتحها، والصوت يتطلب موافقة الضيف.</p><p><strong>هل يدعم الفروع؟</strong> حساب مستقل لكل مطعم في هذه النسخة؛ إدارة الفروع الموحدة مؤجلة.</p><p><strong>هل يوجد دفع؟</strong> هذه نسخة تجريبية غير مدفوعة.</p></section>')
    @app.route("/login",methods=["GET","POST"])
    def login():
        err=""
        if request.method=="POST":
            email=request.form.get("email","").strip().lower()[:254]
            pw=request.form.get("password","")[:1024]
            if not login_limit(email):abort(429)
            u=User.query.filter_by(email=email,enabled=True).first()
            if u and check_password_hash(u.password,pw):
                if u.role=="platform_admin" or (u.tenant_id and (t:=db.session.get(Tenant,u.tenant_id)) and t.enabled):
                    session.clear();session["uid"]=u.id;return redirect(url_for("home"))
            err="بيانات الدخول غير صحيحة / Geçersiz giriş"
        return page("الدخول",'<section><h1>دخول / Giriş</h1>{% if err %}<p role="alert">{{ err }}</p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{ csrf() }}"><label>البريد الإلكتروني<input type="email" name="email" required autocomplete="username"></label><label>كلمة المرور<input type="password" name="password" required autocomplete="current-password"></label><button>دخول</button></form></section>',err=err)
    @app.post("/logout")
    def logout():session.clear();return redirect(url_for("home"))
    @app.get("/admin")
    @roles("platform_admin")
    def admin():
        tenants=Tenant.query.order_by(Tenant.id.desc()).limit(100).all()
        return page("إدارة سحاب",'<section><h1>إدارة سحاب — المطاعم</h1><p>إنشاء مطعم تجريبي وحساب مسؤول له. لا اشتراكات مدفوعة.</p><form method="post" action="/admin/tenants"><input type="hidden" name="csrf" value="{{ csrf() }}"><label>اسم المطعم<input name="name" maxlength="160" required></label><label>بريد المسؤول<input type="email" name="email" required></label><label>كلمة مرور أولية (12+ حرفًا)<input type="password" name="password" minlength="12" required autocomplete="new-password"></label><button>إنشاء مطعم</button></form></section><section><h2>المطاعم</h2>{% for t in tenants %}<div class="ticket"><strong>{{t.name}}</strong><p>{{ "نشط" if t.enabled else "موقوف" }}</p><form method="post" action="/admin/tenants/{{t.id}}/availability"><input type="hidden" name="csrf" value="{{csrf()}}"><input type="hidden" name="enabled" value="{{ "no" if t.enabled else "yes" }}"><button>{{ "إيقاف المطعم" if t.enabled else "استعادة الوصول" }}</button></form></div>{% endfor %}</section>',tenants=tenants)
    def add_user(tenant_id,role):
        email=request.form.get("email","").strip().lower()
        pw=request.form.get("password","")
        if not email or "@" not in email or len(email)>254 or not 12<=len(pw)<=128:abort(400)
        if User.query.filter_by(email=email).first():abort(409)
        u=User(email=email,password=generate_password_hash(pw),tenant_id=tenant_id,role=role)
        db.session.add(u)
    @app.post("/admin/tenants")
    @roles("platform_admin")
    def create_tenant():
        name=request.form.get("name","").strip()
        if not 1<=len(name)<=160:abort(400)
        t=Tenant(name=name);db.session.add(t);db.session.flush()
        add_user(t.id,"owner");db.session.commit();return redirect(url_for("admin"))
    @app.post("/admin/tenants/<int:tenant_id>/availability")
    @roles("platform_admin")
    def tenant_availability(tenant_id):
        t=db.session.get(Tenant,tenant_id)
        value=request.form.get("enabled")
        if not t:abort(404)
        if value not in ("yes","no"):abort(400)
        t.enabled=(value=="yes")
        db.session.commit()
        return redirect(url_for("admin"))
    @app.get("/dashboard")
    @roles("owner","cashier","kitchen")
    def dashboard():
        tickets=Ticket.query.filter_by(tenant_id=g.user.tenant_id).order_by(Ticket.id.desc()).limit(100).all()
        midnight=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)
        counts={state:Ticket.query.filter(Ticket.tenant_id==g.user.tenant_id,Ticket.status==state,Ticket.created_at>=midnight).count() for state in ("preparing","ready","collected","cancelled")}
        staff_members=User.query.filter(User.tenant_id==g.user.tenant_id,User.role.in_(("cashier","kitchen"))).order_by(User.email).limit(200).all() if g.user.role=="owner" else []
        tenant=db.session.get(Tenant,g.user.tenant_id)
        return page("لوحة المطعم",'<section><h1>{{tenant.name}}</h1><p>طلبات الانتظار / Siparişler — {{g.user.role}}</p>{% if g.user.role in ["owner","cashier"] %}<form method="post" action="/tickets"><input type="hidden" name="csrf" value="{{csrf()}}"><label>رقم الطلب / Sipariş no<input name="label" maxlength="40" required></label><button>إصدار رمز الطلب</button></form>{% endif %}<p><a href="/dashboard">تحديث القائمة / Yenile</a> · <a href="/queue">شاشة الانتظار / Bekleme ekranı</a> · <a href="/account/password">تغيير كلمة المرور</a></p>{% if g.user.role=="owner" %}<p>طلبات اليوم (UTC): تحضير {{counts.preparing}} · جاهزة {{counts.ready}} · مسلّمة {{counts.collected}} · ملغاة {{counts.cancelled}}</p>{% endif %}</section><section><div class="tickets">{% for t in tickets %}<div class="ticket"><strong>{{t.label}}</strong><p>{{states[t.status]}}</p>{% if t.status=="preparing" and g.user.role in ["owner","kitchen"] %}<form method="post" action="/tickets/{{t.id}}/ready"><input type="hidden" name="csrf" value="{{csrf()}}"><button>جاهز / Hazır</button></form>{% elif t.status=="ready" and g.user.role in ["owner","cashier"] %}<form method="post" action="/tickets/{{t.id}}/collected"><input type="hidden" name="csrf" value="{{csrf()}}"><button>تم التسليم / Teslim</button></form>{% endif %}{% if t.status in ("preparing","ready") and g.user.role=="owner" %}<form method="post" action="/tickets/{{t.id}}/cancelled"><input type="hidden" name="csrf" value="{{csrf()}}"><button>إلغاء الطلب</button></form>{% endif %}</div>{% else %}<p>لا توجد طلبات</p>{% endfor %}</div></section>{% if g.user.role=="owner" %}<section><h2>إضافة موظف</h2><form method="post" action="/staff"><input type="hidden" name="csrf" value="{{csrf()}}"><label>البريد<input type="email" name="email" required></label><label>كلمة مرور أولية<input type="password" name="password" minlength="12" required autocomplete="new-password"></label><label>الدور<select name="role"><option value="cashier">كاشير</option><option value="kitchen">مطبخ</option></select></label><button>إضافة</button></form><h2>فريق المطعم</h2>{% for member in staff_members %}<div class="ticket"><strong>{{member.email}}</strong><p>{{member.role}} · {{ "نشط" if member.enabled else "موقوف" }}</p><form method="post" action="/staff/{{member.id}}/availability"><input type="hidden" name="csrf" value="{{csrf()}}"><input type="hidden" name="enabled" value="{{ "no" if member.enabled else "yes" }}"><button>{{ "إيقاف الحساب" if member.enabled else "استعادة الحساب" }}</button></form></div>{% endfor %}</section>{% endif %}',tickets=tickets,tenant=tenant,counts=counts,staff_members=staff_members,states={"preparing":"قيد التحضير / Hazırlanıyor","ready":"جاهز / Hazır","collected":"تم التسليم / Teslim","cancelled":"ملغى / İptal"})
    @app.post("/staff")
    @roles("owner")
    def staff():
        role=request.form.get("role")
        if role not in ("cashier","kitchen"):abort(400)
        add_user(g.user.tenant_id,role);db.session.commit();return redirect(url_for("dashboard"))
    @app.post("/staff/<int:user_id>/availability")
    @roles("owner")
    def staff_availability(user_id):
        u=User.query.filter(User.id==user_id,User.tenant_id==g.user.tenant_id,User.role.in_(("cashier","kitchen"))).first()
        value=request.form.get("enabled")
        if not u:abort(404)
        if value not in ("yes","no"):abort(400)
        u.enabled=(value=="yes")
        db.session.commit()
        return redirect(url_for("dashboard"))
    @app.get("/queue")
    @roles("owner","cashier","kitchen")
    def queue():
        return page("شاشة الانتظار",'<section><h1>شاشة الطلبات / Sipariş ekranı</h1><p id="queue-status" aria-live="polite">جاري التحديث…</p><div class="tickets"><div class="ticket"><h2>جاهزة / Hazır</h2><div id="queue-ready" aria-live="polite"></div></div><div class="ticket"><h2>قيد التحضير / Hazırlanıyor</h2><div id="queue-preparing"></div></div></div><p><a href="/dashboard">لوحة المطعم</a></p></section><script src="/queue.js" defer></script>')
    @app.get("/api/queue")
    @roles("owner","cashier","kitchen")
    def queue_data():
        rows=Ticket.query.filter(Ticket.tenant_id==g.user.tenant_id,Ticket.status.in_(("preparing","ready"))).order_by(Ticket.id.asc()).limit(200).all()
        return jsonify(tickets=[{"label":t.label,"status":t.status} for t in rows])
    @app.get("/queue.js")
    def queue_js():
        return app.response_class("""(() => {
const status=document.getElementById('queue-status');
let busy=false;
async function refresh(){
 if(busy||document.hidden)return;busy=true;
 try{
  const r=await fetch('/api/queue',{cache:'no-store'});if(!r.ok||r.redirected)throw Error();
  const data=await r.json();
  for(const state of ['preparing','ready']){
   const container=document.getElementById('queue-'+state);
   const labels=data.tickets.filter(t=>t.status===state).map(t=>{const p=document.createElement('p');p.className='status';p.textContent=t.label;return p;});
   container.replaceChildren(...labels);
  }
  status.textContent='متصل / Bağlı';
 }catch{status.textContent='تعذر التحديث / Bağlantı hatası';}
 finally{busy=false;}
}
setInterval(refresh,5000);document.addEventListener('visibilitychange',refresh);refresh();
})();""",mimetype="application/javascript")
    @app.route("/account/password",methods=["GET","POST"])
    @roles("platform_admin","owner","cashier","kitchen")
    def password_change():
        error=""
        if request.method=="POST":
            old=request.form.get("old","")
            new=request.form.get("new","")
            if not login_limit(g.user.email):abort(429)
            if not 12<=len(new)<=128 or new==old or not check_password_hash(g.user.password,old):error="تعذر تغيير كلمة المرور"
            else:
                g.user.password=generate_password_hash(new);db.session.commit();session.clear();return redirect(url_for("login"))
        return page("كلمة المرور",'<section><h1>تغيير كلمة المرور</h1>{% if error %}<p role="alert">{{error}}</p>{% endif %}<form method="post"><input type="hidden" name="csrf" value="{{csrf()}}"><label>الحالية<input type="password" name="old" required autocomplete="current-password"></label><label>الجديدة (12 حرفًا على الأقل)<input type="password" name="new" minlength="12" maxlength="128" required autocomplete="new-password"></label><button>حفظ</button></form></section>',error=error)
    @app.post("/tickets")
    @roles("owner","cashier")
    def issue():
        label=request.form.get("label","").strip()
        if not 1<=len(label)<=40:abort(400)
        token=secrets.token_urlsafe(32)
        t=Ticket(tenant_id=g.user.tenant_id,label=label,token_hash=digest(token),status="preparing")
        db.session.add(t);db.session.commit()
        guest=url_for("guest",token=token)
        # Relative URLs are shown; the QR uses a configured, canonical public origin.
        origin=os.getenv("PUBLIC_ORIGIN","").rstrip("/")
        if not origin and not production:origin=request.host_url.rstrip("/")
        qr=url_for("qr",token=token) if origin else None
        return page("رمز الطلب",'<section><h1>طلب {{label}}</h1><p>أرِ الضيف هذا الرمز قبل مغادرة الصفحة.</p>{% if qr %}<img alt="QR" width="240" height="240" src="{{qr}}">{% endif %}<p><a href="{{guest}}" target="_blank" rel="noopener">فتح صفحة متابعة الضيف</a></p><p><a href="/dashboard">رجوع للطلبات</a></p></section>',label=label,guest=guest,qr=qr)
    @app.post("/tickets/<int:id>/<target>")
    @roles("owner","cashier","kitchen")
    def transition(id,target):
        if target=="ready" and g.user.role in ("owner","kitchen"):old="preparing"
        elif target=="collected" and g.user.role in ("owner","cashier"):old="ready"
        elif target=="cancelled" and g.user.role=="owner":old=None
        else:abort(403)
        predicate=Ticket.status.in_(("preparing","ready")) if old is None else Ticket.status==old
        result=db.session.execute(update(Ticket).where(Ticket.id==id,Ticket.tenant_id==g.user.tenant_id,predicate).values(status=target))
        if result.rowcount!=1:db.session.rollback();abort(404)
        db.session.commit();return redirect(url_for("dashboard"))
    def get_ticket(token):
        if len(token)!=43 or any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_" for c in token):abort(404)
        t=Ticket.query.filter_by(token_hash=digest(token)).first()
        if not t:abort(404)
        created=t.created_at
        if created.tzinfo is None:created=created.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc)-created>timedelta(days=2):abort(404)
        tenant=db.session.get(Tenant,t.tenant_id)
        if not tenant or not tenant.enabled:abort(404)
        return t
    @app.get("/q/<token>.png")
    @roles("owner","cashier")
    def qr(token):
        t=get_ticket(token)
        if t.tenant_id!=g.user.tenant_id:abort(404)
        origin=os.getenv("PUBLIC_ORIGIN","").rstrip("/") or (request.host_url.rstrip("/") if not production else "")
        if not origin or (production and not origin.startswith("https://")):abort(503)
        img=qrcode.make(origin+url_for("guest",token=token));buf=io.BytesIO();img.save(buf,format="PNG");buf.seek(0)
        return send_file(buf,mimetype="image/png",max_age=0)
    @app.get("/track/<token>")
    def guest(token):
        t=get_ticket(token)
        states={"preparing":"قيد التحضير / Hazırlanıyor","ready":"طلبك جاهز / Siparişiniz hazır","collected":"تم التسليم / Teslim edildi","cancelled":"ملغى / İptal"}
        return page("متابعة الطلب",'<section><small>طلب / Sipariş {{t.label}}</small><h1 class="status" id="order-state" data-state="{{t.status}}" aria-live="polite">{{state}}</h1><p id="connection">تتحدث الحالة تلقائيًا أثناء فتح الصفحة. Sayfa açıkken durum otomatik güncellenir.</p><button id="enable-sound" type="button">تفعيل صوت الجاهزية / Sesi aç</button><p>لا نضمن التنبيه في الخلفية أو على الشاشة المقفلة.</p><a href="{{url_for(\'guest\',token=token)}}">تحديث / Yenile</a></section><script src="/guest.js" defer></script>',t=t,state=states[t.status],token=token)
    @app.get("/api/status/<token>")
    def guest_status(token):
        t=get_ticket(token)
        return jsonify(status=t.status)
    @app.get("/guest.js")
    def guest_js():
        return app.response_class("""(() => {
 const heading=document.getElementById('order-state'), connection=document.getElementById('connection'), sound=document.getElementById('enable-sound');
 if(!heading||!connection||!sound)return;
 const labels={preparing:'قيد التحضير / Hazırlanıyor',ready:'طلبك جاهز / Siparişiniz hazır',collected:'تم التسليم / Teslim edildi',cancelled:'ملغى / İptal'};
 const path=location.pathname.replace(/^\\/track\\//,'/api/status/');
 let last=heading.dataset.state, audio=null, busy=false;
 sound.addEventListener('click',async()=>{try{audio=new(window.AudioContext||window.webkitAudioContext)();await audio.resume();sound.textContent='الصوت مفعّل / Ses açık';sound.disabled=true;}catch{sound.textContent='الصوت غير متاح / Ses kullanılamıyor';}});
 function beep(){if(!audio||audio.state!=='running')return;const o=audio.createOscillator(), g=audio.createGain();o.frequency.value=660;g.gain.setValueAtTime(.12,audio.currentTime);g.gain.exponentialRampToValueAtTime(.001,audio.currentTime+.5);o.connect(g);g.connect(audio.destination);o.start();o.stop(audio.currentTime+.55);}
 async function check(){if(busy||document.hidden)return;busy=true;try{const r=await fetch(path,{cache:'no-store',credentials:'same-origin'});if(!r.ok)throw Error();const v=await r.json();if(!Object.hasOwn(labels,v.status))throw Error();heading.textContent=labels[v.status];connection.textContent='متصل / Bağlı';if(last!=='ready'&&v.status==='ready')beep();last=v.status;}catch{connection.textContent='تعذر التحديث؛ حاول مجددًا / Bağlantı hatası';}finally{busy=false;}}
 setInterval(check,4000);document.addEventListener('visibilitychange',check);check();
})();""",mimetype="application/javascript")
    @app.get("/health")
    def health():
        try:db.session.execute(db.text("SELECT 1"));return jsonify(status="ok")
        except Exception:return jsonify(status="database_unavailable"),503
    @app.cli.command("init-db")
    def init_db():db.create_all()
    @app.cli.command("bootstrap-admin")
    def bootstrap_admin():
        import click
        email=click.prompt("Admin email").strip().lower()
        password=click.prompt("Admin password",hide_input=True,confirmation_prompt=True)
        if len(password)<12 or len(password)>128 or "@" not in email:raise click.ClickException("Invalid credentials")
        if User.query.filter_by(role="platform_admin").first():raise click.ClickException("Platform admin already exists")
        db.session.add(User(email=email,password=generate_password_hash(password),role="platform_admin"));db.session.commit()
    return app
app=create_app()
