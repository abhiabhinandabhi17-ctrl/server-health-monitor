# Server Health Monitoring System

A real-time server health monitoring system built with Flask, MySQL, and Docker. Tracks live CPU, RAM, disk, uptime, and network usage, stores historical data, and sends automated email alerts when configurable thresholds are exceeded.

## Features

- **Live Dashboard** — Auto-refreshing (5s) view of CPU, RAM, Disk, Uptime, and Network usage
- **Historical Reports** — Time-series data visualized with Chart.js
- **Threshold-Based Alerts** — Configurable limits with automatic detection and logging
- **Email Notifications** — Automated alerts sent via Gmail SMTP when thresholds are exceeded
- **Authentication** — Secure login system using Flask-Login and hashed passwords
- **REST API** — JSON endpoint (`/api/metrics`) for programmatic access to live metrics
- **Containerized Database** — MySQL running in Docker via Docker Compose

## Tech Stack

- **Backend:** Python, Flask, SQLAlchemy
- **Database:** MySQL (Docker)
- **Frontend:** HTML5, CSS3, Bootstrap 5, JavaScript, Chart.js
- **Auth:** Flask-Login, Werkzeug password hashing
- **DevOps:** Docker, Docker Compose

## Screenshots

### Login
![Login](screenshots/login.png)

### Dashboard
![Dashboard](screenshots/dashboard.png)

### Reports
![Reports](screenshots/reports.png)

### Alerts
![Alerts](screenshots/alerts.png)

## Setup

1. Clone the repository
2. Create a `.env` file with your database and email credentials
3. Run `docker-compose up -d` to start MySQL
4. Install dependencies: `pip install -r requirements.txt`
5. Run `python app.py`
6. Visit `http://127.0.0.1:5000/login`

## Author

Built by Abhinand