import unittest, re
from app import create_app, db, User, Tenant, Ticket
from werkzeug.security import generate_password_hash

class NidaTests(unittest.TestCase):
    def setUp(self):
        self.app=create_app({"TESTING":True,"SECRET_KEY":"test-only-not-for-production","SQLALCHEMY_DATABASE_URI":"sqlite:///:memory:"})
        with self.app.app_context():
            db.create_all()
            t1=Tenant(name="Restaurant A");t2=Tenant(name="Restaurant B")
            db.session.add_all([t1,t2]);db.session.flush()
            self.a=t1.id;self.b=t2.id
            for email,role,tid in [("owner@example.test","owner",self.a),("kitchen@example.test","kitchen",self.a),("cashier@example.test","cashier",self.a),("other@example.test","owner",self.b),("admin@example.test","platform_admin",None)]:
                db.session.add(User(email=email,role=role,tenant_id=tid,password=generate_password_hash("example-test-password")))
            db.session.commit()
        self.client=self.app.test_client()
    def csrf(self,c=None):
        c=c or self.client
        with c.session_transaction() as s:
            if "csrf" not in s:s["csrf"]="test-csrf-token"
            return s["csrf"]
    def post(self,path,data=None,c=None):
        c=c or self.client
        return c.post(path,data=dict(data or {},csrf=self.csrf(c)))
    def login(self,email,c=None):
        c=c or self.client
        return self.post("/login",{"email":email,"password":"example-test-password"},c)
    def issue(self,c=None):
        c=c or self.client
        r=self.post("/tickets",{"label":"A-12"},c)
        self.assertEqual(r.status_code,200)
        token=re.search(r'/track/([A-Za-z0-9_-]{43})',r.get_data(as_text=True)).group(1)
        with self.app.app_context():
            id=Ticket.query.filter_by(label="A-12").first().id
        return id,token
    def test_guest_status_journey(self):
        self.login("cashier@example.test")
        id,token=self.issue()
        guest=self.app.test_client()
        self.assertEqual(guest.get("/api/status/"+token).json["status"],"preparing")
        self.assertEqual(self.client.get("/q/"+token+".png").mimetype,"image/png")
        self.assertEqual(self.post(f"/tickets/{id}/ready").status_code,403)
        kitchen=self.app.test_client();self.login("kitchen@example.test",kitchen)
        self.assertEqual(self.post(f"/tickets/{id}/ready",c=kitchen).status_code,302)
        self.assertEqual(guest.get("/api/status/"+token).json["status"],"ready")
        self.assertEqual(self.post(f"/tickets/{id}/collected").status_code,302)
        self.assertEqual(guest.get("/api/status/"+token).json["status"],"collected")
        self.assertEqual(self.post(f"/tickets/{id}/collected").status_code,404)
    def test_tenant_isolation(self):
        self.login("owner@example.test");id,token=self.issue()
        other=self.app.test_client();self.login("other@example.test",other)
        self.assertNotIn("A-12",other.get("/dashboard").get_data(as_text=True))
        self.assertEqual(self.post(f"/tickets/{id}/ready",c=other).status_code,404)
        self.assertEqual(other.get("/q/"+token+".png").status_code,404)
        self.assertEqual(other.get("/admin").status_code,403)
    def test_csrf_and_public_access(self):
        self.assertEqual(self.client.post("/login",data={"email":"a"}).status_code,403)
        self.assertEqual(self.client.get("/dashboard").status_code,302)
        self.assertEqual(self.client.get("/api/status/invalid").status_code,404)
        self.assertEqual(self.client.get("/health").json,{"status":"ok"})
    def test_owner_staff_scope(self):
        self.login("owner@example.test")
        self.assertEqual(self.post("/staff",{"email":"new@example.test","password":"long-example-password","role":"platform_admin"}).status_code,400)
        self.assertEqual(self.post("/staff",{"email":"new@example.test","password":"long-example-password","role":"kitchen"}).status_code,302)
        with self.app.app_context():
            u=User.query.filter_by(email="new@example.test").one()
            self.assertEqual(u.tenant_id,self.a)
            self.assertNotEqual(u.password,"long-example-password")
    def test_platform_provision(self):
        self.login("admin@example.test")
        self.assertEqual(self.client.get("/admin").status_code,200)
        self.assertEqual(self.post("/admin/tenants",{"name":"Pilot C","email":"pilot@example.test","password":"long-example-password"}).status_code,302)
        with self.app.app_context():
            u=User.query.filter_by(email="pilot@example.test").one()
            self.assertEqual(u.role,"owner")
            self.assertEqual(db.session.get(Tenant,u.tenant_id).name,"Pilot C")
    def test_queue_and_cancel(self):
        self.login("owner@example.test")
        id,token=self.issue()
        self.assertEqual(self.client.get("/api/queue").json,{"tickets":[{"label":"A-12","status":"preparing"}]})
        other=self.app.test_client();self.login("other@example.test",other)
        self.assertEqual(other.get("/api/queue").json,{"tickets":[]})
        self.assertEqual(self.post(f"/tickets/{id}/cancelled",c=other).status_code,404)
        kitchen=self.app.test_client();self.login("kitchen@example.test",kitchen)
        self.assertEqual(self.post(f"/tickets/{id}/cancelled",c=kitchen).status_code,403)
        self.assertEqual(self.post(f"/tickets/{id}/cancelled").status_code,302)
        self.assertEqual(self.client.get("/api/queue").json,{"tickets":[]})
        self.assertEqual(self.app.test_client().get("/api/status/"+token).json,{"status":"cancelled"})
    def test_suspend_staff_and_tenant(self):
        self.login("owner@example.test")
        id,token=self.issue()
        kitchen=self.app.test_client();self.login("kitchen@example.test",kitchen)
        with self.app.app_context():
            staff_id=User.query.filter_by(email="kitchen@example.test").one().id
            other_id=User.query.filter_by(email="other@example.test").one().id
        self.assertEqual(self.post(f"/staff/{other_id}/availability",{"enabled":"no"}).status_code,404)
        self.assertEqual(self.post(f"/staff/{staff_id}/availability",{"enabled":"no"}).status_code,302)
        self.assertEqual(kitchen.get("/dashboard").status_code,302)
        admin=self.app.test_client();self.login("admin@example.test",admin)
        self.assertEqual(self.post(f"/admin/tenants/{self.a}/availability",{"enabled":"no"},admin).status_code,302)
        self.assertEqual(self.client.get("/dashboard").status_code,302)
        self.assertEqual(self.app.test_client().get("/api/status/"+token).status_code,404)
    def test_password_change_and_expired_guest(self):
        from datetime import datetime, timezone, timedelta
        self.login("owner@example.test")
        id,token=self.issue()
        with self.app.app_context():
            t=db.session.get(Ticket,id);t.created_at=datetime.now(timezone.utc)-timedelta(days=3);db.session.commit()
        self.assertEqual(self.app.test_client().get("/api/status/"+token).status_code,404)
        self.assertEqual(self.post("/account/password",{"old":"example-test-password","new":"replacement-password-123"}).status_code,302)
        self.assertEqual(self.client.get("/dashboard").status_code,302)
        self.assertEqual(self.post("/login",{"email":"owner@example.test","password":"replacement-password-123"}).status_code,302)
        self.assertEqual(self.client.get("/dashboard").status_code,200)
if __name__=="__main__":unittest.main()
