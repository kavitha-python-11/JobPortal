from flask import Flask, render_template, request, redirect, session
from models import db, User, Job, Application
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

import os
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "jobportal-dev-key")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///jobportal.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


# Home page
@app.route("/")
def home():

    # Get the latest 5 jobs from database
    latest_jobs = Job.query.order_by(Job.id.desc()).limit(5).all()

    return render_template(
        "index.html",
        latest_jobs=latest_jobs
    )

# User registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            return "Email already registered!"

        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role=role
        )

        db.session.add(user)
        db.session.commit()

        return redirect("/login")

    return render_template("register.html")


# User login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password_hash, password):
            session["user_id"] = user.id
            session["role"] = user.role
            session["name"] = user.name

            if user.role == "admin":
                return redirect("/admin")

            return redirect("/")

        return "Invalid email or password!"

    return render_template("login.html")


# Search and display jobs
@app.route("/jobs")
def jobs():
    location = request.args.get("location", "")
    category = request.args.get("category", "")
    company = request.args.get("company", "")

    query = Job.query

    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))

    if category:
        query = query.filter(Job.category.ilike(f"%{category}%"))

    if company:
        query = query.filter(Job.company.ilike(f"%{company}%"))

    all_jobs = query.order_by(Job.id.desc()).all()

    return render_template("jobs.html", jobs=all_jobs)


# Post a new job
@app.route("/post-job", methods=["GET", "POST"])
def post_job():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "employer":
        return "Only employers can post jobs!"

    if request.method == "POST":
        job = Job(
            employer_id=session["user_id"],
            title=request.form["title"],
            company=request.form["company"],
            description=request.form["description"],
            salary=request.form["salary"],
            location=request.form["location"],
            category=request.form["category"]
        )

        db.session.add(job)
        db.session.commit()

        return redirect("/jobs")

    return render_template("post_job.html")


# Apply for a job
@app.route("/apply/<int:job_id>")
def apply_job(job_id):
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "job_seeker":
        return "Only job seekers can apply!"

    job = Job.query.get_or_404(job_id)

    existing_application = Application.query.filter_by(
        job_id=job.id,
        applicant_id=session["user_id"]
    ).first()

    if existing_application:
        return "You have already applied for this job!"

    application = Application(
        job_id=job.id,
        applicant_id=session["user_id"]
    )

    db.session.add(application)
    db.session.commit()

    return "Application submitted successfully!"


# View applied jobs
@app.route("/my-applications")
def my_applications():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "job_seeker":
        return "Only job seekers can view applications!"

    applications = Application.query.filter_by(
        applicant_id=session["user_id"]
    ).order_by(Application.id.desc()).all()

    return render_template(
        "my_applications.html",
        applications=applications
    )


# Manage jobs posted by employer
@app.route("/manage-jobs")
def manage_jobs():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "employer":
        return "Only employers can manage jobs!"

    jobs = Job.query.filter_by(
        employer_id=session["user_id"]
    ).order_by(Job.id.desc()).all()

    return render_template("manage_jobs.html", jobs=jobs)


# Edit an existing job
@app.route("/edit-job/<int:job_id>", methods=["GET", "POST"])
def edit_job(job_id):
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "employer":
        return "Only employers can edit jobs!"

    job = Job.query.filter_by(
        id=job_id,
        employer_id=session["user_id"]
    ).first_or_404()

    if request.method == "POST":
        job.title = request.form["title"]
        job.company = request.form["company"]
        job.description = request.form["description"]
        job.salary = request.form["salary"]
        job.location = request.form["location"]
        job.category = request.form["category"]

        db.session.commit()
        return redirect("/manage-jobs")

    return render_template("edit_job.html", job=job)


# Delete a job (Employer)
@app.route("/delete-job/<int:job_id>")
def delete_job(job_id):
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "employer":
        return "Only employers can delete jobs!"

    job = Job.query.filter_by(
        id=job_id,
        employer_id=session["user_id"]
    ).first_or_404()

    Application.query.filter_by(job_id=job.id).delete()

    db.session.delete(job)
    db.session.commit()

    return redirect("/manage-jobs")


# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# Create database tables
with app.app_context():
    db.create_all()


# Create admin account
with app.app_context():
    admin = User.query.filter_by(email="admin@jobportal.com").first()

    if not admin:
        admin = User(
            name="Admin",
            email="admin@jobportal.com",
            password_hash=generate_password_hash(os.environ.get("ADMIN_PASSWORD")),
            role="admin"
        )

        db.session.add(admin)
        db.session.commit()


# Admin Dashboard
@app.route("/admin")
def admin_dashboard():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return "Access denied! Admin only."

    users = User.query.all()
    jobs = Job.query.all()

    return render_template(
        "admin_dashboard.html",
        users=users,
        jobs=jobs
    )


# Delete User (Admin Only)
@app.route("/admin/delete-user/<int:user_id>", methods=["POST"])
def delete_user(user_id):
    if "user_id" not in session or session.get("role") != "admin":
        return "Access denied! Admin only."

    if user_id == session["user_id"]:
        return "Admin cannot delete their own account!"

    user = User.query.get_or_404(user_id)

    applications = Application.query.filter_by(
        applicant_id=user.id
    ).all()

    for application in applications:
        db.session.delete(application)

    if user.role == "employer":
        jobs = Job.query.filter_by(employer_id=user.id).all()

        for job in jobs:
            Application.query.filter_by(job_id=job.id).delete()
            db.session.delete(job)

    db.session.delete(user)
    db.session.commit()

    return redirect("/admin")


# Delete Job (Admin Only)
@app.route("/admin/delete-job/<int:job_id>", methods=["POST"])
def admin_delete_job(job_id):
    if "user_id" not in session or session.get("role") != "admin":
        return "Access denied! Admin only."

    job = Job.query.get_or_404(job_id)

    Application.query.filter_by(job_id=job.id).delete()

    db.session.delete(job)
    db.session.commit()

    return redirect("/admin")


if __name__ == "__main__":
    app.run(debug=True)