import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.base import JobLookupError
from config import Config
from extensions import db, login_manager
from models import User, Monitor, Check
from monitoring import check_monitor, validate_public_url

scheduler=BackgroundScheduler(daemon=True)

def create_app():
    app=Flask(__name__); app.config.from_object(Config)
    db.init_app(app); login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id): return db.session.get(User, int(user_id))

    def scheduled_check(monitor_id):
        with app.app_context(): check_monitor(monitor_id)

    def add_job(m):
        job_id=f"monitor_{m.id}"
        try: scheduler.remove_job(job_id)
        except JobLookupError: pass
        scheduler.add_job(scheduled_check, "interval", minutes=m.interval_minutes,
                          id=job_id, args=[m.id], replace_existing=True)

    @app.route("/")
    def home():
        if current_user.is_authenticated: return redirect(url_for("dashboard"))
        return render_template("home.html")

    @app.route("/register", methods=["GET","POST"])
    def register():
        if request.method=="POST":
            email=request.form.get("email","").strip().lower()
            password=request.form.get("password","")
            if not email or len(password)<8:
                flash("Enter an email and a password of at least 8 characters."); return redirect(url_for("register"))
            if User.query.filter_by(email=email).first():
                flash("That email is already registered."); return redirect(url_for("register"))
            user = User(email=email,password_hash=generate_password_hash(password, method="pbkdf2:sha256"))
            db.session.add(user); db.session.commit(); login_user(user)
            return redirect(url_for("dashboard"))
        return render_template("register.html")

    @app.route("/login", methods=["GET","POST"])
    def login():
        if request.method=="POST":
            user=User.query.filter_by(email=request.form.get("email","").strip().lower()).first()
            if user and check_password_hash(user.password_hash,request.form.get("password","")):
                login_user(user); return redirect(url_for("dashboard"))
            flash("Invalid email or password.")
        return render_template("login.html")

    @app.route("/logout")
    @login_required
    def logout(): logout_user(); return redirect(url_for("home"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        monitors=Monitor.query.filter_by(user_id=current_user.id).order_by(Monitor.created_at.desc()).all()
        total=len(monitors); up=sum(m.status=="UP" for m in monitors); down=sum(m.status=="DOWN" for m in monitors)
        return render_template("dashboard.html", monitors=monitors,total=total,up=up,down=down)

    @app.route("/monitors/add", methods=["GET","POST"])
    @login_required
    def add_monitor():
        if request.method=="POST":
            name=request.form.get("name","").strip(); url=request.form.get("url","").strip()
            try:
                interval=int(request.form.get("interval","5"))
                if interval not in [1,5,10,30]: raise ValueError("Choose a valid monitoring interval.")
                validate_public_url(url)
                if not name: raise ValueError("Monitor name is required.")
                m=Monitor(user_id=current_user.id,name=name,url=url,interval_minutes=interval)
                db.session.add(m); db.session.commit(); add_job(m)
                scheduler.add_job(scheduled_check, "date", id=f"initial_{m.id}", args=[m.id])
                flash("Monitor added. First check is starting.")
                return redirect(url_for("dashboard"))
            except Exception as e:
                db.session.rollback(); flash(str(e))
        return render_template("add_monitor.html")

    @app.route("/monitor/<int:monitor_id>")
    @login_required
    def detail(monitor_id):
        m=Monitor.query.filter_by(id=monitor_id,user_id=current_user.id).first_or_404()
        checks=Check.query.filter_by(monitor_id=m.id).order_by(Check.checked_at.desc()).limit(100).all()
        # Chart data in chronological order
        chart=list(reversed(checks))
        labels=[c.checked_at.strftime("%m-%d %H:%M") for c in chart]
        values=[c.response_ms if c.response_ms is not None else 0 for c in chart]
        return render_template("detail.html",m=m,checks=checks,labels=labels,values=values)

    @app.route("/monitor/<int:monitor_id>/check", methods=["POST"])
    @login_required
    def manual_check(monitor_id):
        m=Monitor.query.filter_by(id=monitor_id,user_id=current_user.id).first_or_404()
        check_monitor(m.id); flash("Check completed."); return redirect(url_for("detail",monitor_id=m.id))

    @app.route("/monitor/<int:monitor_id>/delete", methods=["POST"])
    @login_required
    def delete_monitor(monitor_id):
        m=Monitor.query.filter_by(id=monitor_id,user_id=current_user.id).first_or_404()
        try: scheduler.remove_job(f"monitor_{m.id}")
        except JobLookupError: pass
        db.session.delete(m); db.session.commit(); flash("Monitor deleted.")
        return redirect(url_for("dashboard"))

    with app.app_context():
        db.create_all()
        for m in Monitor.query.all(): add_job(m)
    return app

app=create_app()
if not scheduler.running: scheduler.start()
if __name__=="__main__":
    app.run(debug=True, use_reloader=False)
