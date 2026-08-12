import time
import json
from datetime import datetime, timedelta
import datetime as dt_module          # ✅ added for timezone
from pythonping import ping
import threading
import db
import smtplib
from email.mime.text import MIMEText

with open("devices.json") as f:
    devices = json.load(f)

failure_counts = {dev["name"]: 0 for dev in devices}
open_incidents = {}        # device -> (ticket_id, severity)
SEVERITY_ESCALATION = {
    "Critical": 15,   # seconds (demo)
    "High": 30,
    "Medium": 60,
    "Low": 120
}
CORRELATION_WINDOW = 60    # seconds window for site‑level power correlation
site_failures = {}

def send_escalation_alert(ticket_id, device, fault_type):
    """Print escalation alert (and optionally send real email)"""
    print(f"\n{'='*50}")
    print(f"🚨 ESCALATION ALERT – Ticket #{ticket_id}")
    print(f"Device      : {device}")
    print(f"Fault       : {fault_type}")
    print(f"Time        : {datetime.now(dt_module.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"Action      : Immediate investigation required")
    print(f"{'='*50}\n")

    # ---- For real email, uncomment the block below ----
    # try:
    #     msg = MIMEText(f"""\
    #     ESCALATION ALERT
    #     Ticket : #{ticket_id}
    #     Device : {device}
    #     Fault  : {fault_type}
    #
    #     Please investigate immediately.
    #     """)
    #     msg['Subject'] = f"ESCALATED: {device} down – Ticket #{ticket_id}"
    #     msg['From'] = "noc@summitcomm.com.bd"
    #     msg['To'] = "oncall-engineer@summitcomm.com.bd"
    #
    #     with smtplib.SMTP('smtp.gmail.com', 587) as server:
    #         server.starttls()
    #         server.login("your_email@gmail.com", "your_app_password")
    #         server.send_message(msg)
    # except Exception as e:
    #     print(f"Email failed: {e}")

def simulate_night_call(ticket_id, device):
    """Simulate night shift call to client (22:00-06:00 UTC for demo)"""
    now = datetime.now(dt_module.timezone.utc)
    # Simulate night shift: between 22:00 and 06:00 UTC (adjust as you like)
    if 22 <= now.hour or now.hour < 6:
        print("\n📞 NIGHT SHIFT CALL INITIATED")
        print("   Calling client...")
        time.sleep(1)
        print(f"   Client: Hello?")
        time.sleep(1)
        print(f"   NOC Engineer: This is Summit NOC. We detected {device} is down.")
        print(f"   NOC Engineer: Ticket #{ticket_id} has been created. We're investigating.")
        print(f"   NOC Engineer: We'll update you within 15 minutes.")
        print("   Call logged in ticket.\n")

def check_device(device):
    name = device["name"]
    ip = device["ip"]
    site = device["site"]
    severity = device.get("severity", "Low")
    
    # ✅ Skip devices under maintenance
    if db.is_device_under_maintenance(name):
        print(f"[MAINT] {name} – under maintenance, skipping")
        return
    
    try:
        response = ping(ip, count=2, timeout=1)
        success = response.success()
    except:
        success = False

    if success:
        failure_counts[name] = 0
        print(f"[OK] {name} ({ip}) is UP")
    else:
        failure_counts[name] += 1
        print(f"[FAIL] {name} ({ip}) DOWN - failures: {failure_counts[name]}")

        if failure_counts[name] == 3 and name not in open_incidents:
            now = datetime.now(dt_module.timezone.utc)
            site_failures.setdefault(site, []).append(now)
            cutoff = now - timedelta(seconds=CORRELATION_WINDOW)
            site_failures[site] = [t for t in site_failures[site] if t > cutoff]

            if len(site_failures[site]) >= 2:
                existing_power = db.get_ticket_by_device(f"Power-{site}")
                if not existing_power:
                    ticket_id = db.create_ticket(f"Power-{site}", "Suspected Power Issue")
                    print(f"*** CORRELATED POWER ISSUE at {site} -> Ticket {ticket_id}")
                    # ✅ Store with severity
                    open_incidents[f"Power-{site}"] = (ticket_id, "Critical")
            else:
                ticket_id = db.create_ticket(name, "Device Down - Last Mile/Network")
                print(f"*** TICKET {ticket_id} created for {name}")
                # ✅ Store as tuple (ticket_id, severity)
                open_incidents[name] = (ticket_id, severity)

def escalation_worker():
    while True:
        time.sleep(5)   # check more frequently
        now = datetime.now(dt_module.timezone.utc)
        for device, (ticket_id, severity) in list(open_incidents.items()):
            conn = db.get_connection()
            cur = conn.cursor()
            cur.execute("SELECT created_at, status FROM tickets WHERE id=%s;", (ticket_id,))
            row = cur.fetchone()
            cur.close()
            conn.close()

            if not row or row[1] == "Closed":
                if device in open_incidents:
                    del open_incidents[device]
                continue

            created_at = row[0]
            # ✅ Use severity-based escalation delay
            delay = SEVERITY_ESCALATION.get(severity, 120)   # default 120s
            if (now - created_at).total_seconds() > delay and row[1] == "Open":
                db.escalate_ticket(ticket_id)
                print(f"🚨 ESCALATED Ticket {ticket_id} for {device} (severity: {severity})")
                # ✅ Send escalation alert and night call
                send_escalation_alert(ticket_id, device, "Device Down")
                simulate_night_call(ticket_id, device)

def main():
    print("NOC Watchtower starting (PostgreSQL backend)...")
    db.init_db()
    threading.Thread(target=escalation_worker, daemon=True).start()
    while True:
        for device in devices:
            check_device(device)
        time.sleep(10)

if __name__ == "__main__":
    main()