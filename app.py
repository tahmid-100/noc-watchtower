from flask import Flask, render_template, request, redirect, url_for, jsonify
from psycopg2.extras import RealDictCursor
import db
import json
import subprocess
import platform

app = Flask(__name__)

with open("devices.json") as f:
    devices = json.load(f)

maintenance_mode = False   # simple toggle for demo

@app.route("/")
def dashboard():
    device_status = []
    for dev in devices:
        name = dev["name"]
        ticket = db.get_ticket_by_device(name)
        if ticket and ticket["status"] != "Closed":
            status = "DOWN"
            fault = ticket["fault_type"]
            ticket_id = ticket["id"]
        else:
            status = "UP"
            fault = "-"
            ticket_id = None
        device_status.append({
            "name": name, "ip": dev["ip"], "site": dev["site"],
            "status": status, "fault": fault, "ticket_id": ticket_id
        })
    power_tickets = [t for t in db.get_open_tickets() if "Power" in t["device"]]
    return render_template("dashboard.html",
                           device_status=device_status,
                           power_issues=power_tickets,
                           maintenance=maintenance_mode)

@app.route("/tickets")
def tickets():
    all_tickets = db.get_open_tickets()
    return render_template("tickets.html", tickets=all_tickets)

@app.route("/ticket/<int:ticket_id>/close", methods=["POST"])
def close_ticket(ticket_id):
    comments = request.form.get("comments", "Closed from NOC dashboard")
    db.close_ticket(ticket_id, comments)
    return redirect(url_for("tickets"))

@app.route("/ticket/<int:ticket_id>/lastmile", methods=["POST"])
def last_mile_check(ticket_id):
    device_ip = "127.0.0.99"   # hardcoded for demo; you can fetch from devices.json
    param = "-n" if platform.system().lower() == "windows" else "-c"
    try:
        result = subprocess.run(
            ["ping", param, "4", device_ip],
            capture_output=True, text=True, timeout=10
        )
        output = result.stdout + result.stderr
    except Exception as e:
        output = str(e)

    conn = db.get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE tickets SET comments = COALESCE(comments, '') || %s WHERE id = %s;",
        (f"\n[Last Mile Check]\n{output}", ticket_id)
    )
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for("tickets"))

@app.route("/maintenance/toggle", methods=["POST"])
def toggle_maintenance():
    global maintenance_mode
    maintenance_mode = not maintenance_mode
    return redirect(url_for("dashboard"))

@app.route("/maintenance/schedule", methods=["POST"])
def schedule_maintenance():
    device = request.form.get("device")
    start = request.form.get("start")   # format: 'YYYY-MM-DD HH:MM'
    end = request.form.get("end")
    reason = request.form.get("reason", "Planned work")
    db.add_maintenance(device, start, end, reason)
    return redirect(url_for("dashboard"))

@app.route("/api/stats")
def stats():
    conn = db.get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT status, COUNT(*) as count FROM tickets GROUP BY status")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify([dict(r) for r in rows])

if __name__ == "__main__":
    db.init_db()
    app.run(debug=True, port=5000) 
