import os
class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    SQLALCHEMY_DATABASE_URI = "sqlite:///monitor.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
