from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Create database object
db = SQLAlchemy()


# User Table
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)


# Job Table
class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    salary = db.Column(db.String(50))
    location = db.Column(db.String(100))
    category = db.Column(db.String(100))
    company = db.Column(db.String(100))


# Application Table
class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("job.id"), nullable=False)
    job = db.relationship("Job")
    applicant_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    resume_filename = db.Column(db.String(200))
    status = db.Column(db.String(30), default="Pending")
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)