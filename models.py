from datetime import datetime
from flask_login import UserMixin
from extensions import db

class User(UserMixin, db.Model):
    id=db.Column(db.Integer, primary_key=True)
    email=db.Column(db.String(255), unique=True, nullable=False)
    password_hash=db.Column(db.String(255), nullable=False)
    monitors=db.relationship("Monitor", backref="owner", cascade="all, delete-orphan")

class Monitor(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    name=db.Column(db.String(120), nullable=False)
    url=db.Column(db.String(2048), nullable=False)
    interval_minutes=db.Column(db.Integer, nullable=False, default=5)
    status=db.Column(db.String(10), nullable=True)
    last_checked=db.Column(db.DateTime, nullable=True)
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
    checks=db.relationship("Check", backref="monitor", cascade="all, delete-orphan", order_by="Check.checked_at.desc()")

class Check(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    monitor_id=db.Column(db.Integer, db.ForeignKey("monitor.id"), nullable=False)
    status=db.Column(db.String(10), nullable=False)
    status_code=db.Column(db.Integer, nullable=True)
    response_ms=db.Column(db.Float, nullable=True)
    error=db.Column(db.String(250), nullable=True)
    checked_at=db.Column(db.DateTime, default=datetime.utcnow, index=True)
