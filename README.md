# PulseWatch Website & API Monitoring Platform

## Setup (macOS / Windows / Linux)
1. Install Python 3.10+ and VS Code.
2. Extract this project, open the folder in VS Code.
3. Create a virtual environment:
   - macOS/Linux: `python3 -m venv .venv`
   - Windows: `py -m venv .venv`
4. Activate it:
   - macOS/Linux: `source .venv/bin/activate`
   - Windows: `.venv\\Scripts\\activate`
5. Install dependencies: `pip install -r requirements.txt`
6. Copy `.env.example` to `.env` and set a secret key. (This starter does not automatically load .env; export variables in your terminal or install python-dotenv and add it.)
7. Run: `python app.py`
8. Open http://127.0.0.1:5000

Database: SQLite, automatically created in Flask's instance folder.

## Email alerts (optional)
Set SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD and ALERT_FROM as environment variables. Configure these in your shell before launching. The app sends emails only on status transitions / first failure.

## Features
Registration/login, monitor CRUD, scheduled checks, manual check, status history, response-time graph, optional email alert.

## Safety
This educational starter accepts only HTTP/HTTPS and attempts to block private/reserved IPs. DNS rebinding and redirect handling require additional protections for production. It does not follow redirects. Use only on endpoints you own or have permission to monitor. Add CSRF protection, rate limits, robust SSRF defenses, secure deployment, and production database before public hosting.
