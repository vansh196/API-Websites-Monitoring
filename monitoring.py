import socket, ipaddress, time, requests, os, smtplib
from email.message import EmailMessage
from urllib.parse import urlparse
from extensions import db
from models import Monitor, Check

def validate_public_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("URL must begin with http:// or https://")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not allowed.")
    try:
        addresses = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme=="https" else 80))
    except socket.gaierror:
        raise ValueError("Hostname could not be resolved.")
    for item in addresses:
        ip = ipaddress.ip_address(item[4][0])
        if not ip.is_global:
            raise ValueError("Monitoring private, local, or reserved network addresses is blocked.")
    return url

def send_alert(monitor, message):
    host=os.getenv("SMTP_HOST"); user=os.getenv("SMTP_USER"); password=os.getenv("SMTP_PASSWORD")
    sender=os.getenv("ALERT_FROM") or user
    if not (host and user and password and sender and monitor.owner.email):
        return
    msg=EmailMessage()
    msg["Subject"]=f"Monitor alert: {monitor.name}"
    msg["From"]=sender; msg["To"]=monitor.owner.email
    msg.set_content(f"{monitor.name} ({monitor.url})\n\n{message}")
    try:
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT","587")), timeout=10) as server:
            server.starttls(); server.login(user,password); server.send_message(msg)
    except Exception as e:
        print("Email alert error:", e)

def check_monitor(monitor_id):
    monitor=Monitor.query.get(monitor_id)
    if not monitor: return
    old_status=monitor.status
    start=time.perf_counter()
    status_code=None; error=None; new_status="DOWN"
    response_ms=None
    try:
        validate_public_url(monitor.url)
        r=requests.get(monitor.url, timeout=12, allow_redirects=False,
                       headers={"User-Agent":"SimpleMonitor/1.0"})
        response_ms=round((time.perf_counter()-start)*1000,2)
        status_code=r.status_code
        new_status="UP" if 200 <= r.status_code < 400 else "DOWN"
        if new_status=="DOWN": error=f"HTTP status {r.status_code}"
    except Exception as e:
        response_ms=round((time.perf_counter()-start)*1000,2)
        error=str(e)[:250]
    check=Check(monitor_id=monitor.id, status=new_status, status_code=status_code,
                response_ms=response_ms, error=error)
    monitor.status=new_status
    monitor.last_checked=db.func.current_timestamp()
    db.session.add(check); db.session.commit()
    if old_status and old_status != new_status:
        send_alert(monitor, f"Status changed from {old_status} to {new_status}. Error: {error or 'none'}")
    elif not old_status and new_status=="DOWN":
        send_alert(monitor, f"Initial check failed. Error: {error or 'none'}")
