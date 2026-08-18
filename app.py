from flask import Flask, jsonify, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import psutil
import time
import smtplib
import os
from email.mime.text import MIMEText
from datetime import datetime

load_dotenv()

app = Flask("server_monitor")
app.config['SECRET_KEY'] = 'change-this-secret-key-later'
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
    "SQLALCHEMY_DATABASE_URI",
    "mysql+pymysql://monitor_user:monitor_pass@localhost:3306/server_monitor"
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password_hash = db.Column(db.String(200))

class MetricSnapshot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    cpu = db.Column(db.Float)
    ram = db.Column(db.Float)
    disk = db.Column(db.Float)

class Threshold(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cpu_limit = db.Column(db.Float, default=90.0)
    ram_limit = db.Column(db.Float, default=90.0)
    disk_limit = db.Column(db.Float, default=90.0)

class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    metric = db.Column(db.String(20))
    value = db.Column(db.Float)
    limit_value = db.Column(db.Float)

with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def send_alert_email(metric, value, limit):
    sender_email = os.getenv("MAIL_SENDER")
    sender_password = os.getenv("MAIL_PASSWORD")
    receiver_email = os.getenv("MAIL_RECEIVER")

    subject = f"Server Alert: {metric} exceeded threshold"
    body = f"{metric} usage is at {value}%, exceeding your threshold of {limit}%."

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = receiver_email

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, receiver_email, msg.as_string())
    except Exception as e:
        print("Email failed to send:", e)

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect("/dashboard")
        else:
            error = "Invalid username or password"
    return render_template("login.html", error=error)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect("/login")

@app.route("/")
def home():
    return "<h1>Hello! My Server Health Monitor is starting</h1>"

@app.route("/about")
def about():
    return "<h1>This is the About page</h1><p>Built with Flask by Abhinand</p>"

@app.route("/stats")
def stats():
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory().percent
    disk = psutil.disk_usage('/').percent
    return f"<h1>Live Server Stats</h1><p>CPU Usage: {cpu}%</p><p>RAM Usage: {ram}%</p><p>Disk Usage: {disk}%</p>"

@app.route("/api/metrics")
def api_metrics():
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory().percent
    disk = psutil.disk_usage('/').percent

    boot_time = psutil.boot_time()
    uptime_seconds = time.time() - boot_time
    uptime_hours = round(uptime_seconds / 3600, 1)

    net = psutil.net_io_counters()
    sent_mb = round(net.bytes_sent / (1024 * 1024), 2)
    recv_mb = round(net.bytes_recv / (1024 * 1024), 2)

    threshold = Threshold.query.first()
    if threshold:
        if cpu > threshold.cpu_limit:
            db.session.add(Alert(metric="CPU", value=cpu, limit_value=threshold.cpu_limit))
            send_alert_email("CPU", cpu, threshold.cpu_limit)
        if ram > threshold.ram_limit:
            db.session.add(Alert(metric="RAM", value=ram, limit_value=threshold.ram_limit))
            send_alert_email("RAM", ram, threshold.ram_limit)
        if disk > threshold.disk_limit:
            db.session.add(Alert(metric="Disk", value=disk, limit_value=threshold.disk_limit))
            send_alert_email("Disk", disk, threshold.disk_limit)

    snapshot = MetricSnapshot(cpu=cpu, ram=ram, disk=disk)
    db.session.add(snapshot)
    db.session.commit()

    return jsonify({
        "cpu": cpu,
        "ram": ram,
        "disk": disk,
        "uptime_hours": uptime_hours,
        "net_sent_mb": sent_mb,
        "net_recv_mb": recv_mb
    })

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")

@app.route("/reports")
@login_required
def reports():
    snapshots = MetricSnapshot.query.order_by(MetricSnapshot.timestamp.desc()).limit(50).all()
    return render_template("reports.html", snapshots=snapshots)

@app.route("/settings")
@login_required
def settings():
    threshold = Threshold.query.first()
    if not threshold:
        threshold = Threshold()
        db.session.add(threshold)
        db.session.commit()
    saved = request.args.get("saved")
    return render_template("settings.html", threshold=threshold, saved=saved)

@app.route("/settings/update", methods=["POST"])
@login_required
def update_settings():
    threshold = Threshold.query.first()
    threshold.cpu_limit = float(request.form["cpu_limit"])
    threshold.ram_limit = float(request.form["ram_limit"])
    threshold.disk_limit = float(request.form["disk_limit"])
    db.session.commit()
    return redirect("/settings?saved=1")

@app.route("/alerts")
@login_required
def alerts():
    alert_list = Alert.query.order_by(Alert.timestamp.desc()).limit(50).all()
    return render_template("alerts.html", alerts=alert_list)

if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)