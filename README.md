# NOC Watchtower – Network Monitoring & Ticket Management System

## Overview

**NOC Watchtower** is a comprehensive Network Operations Center (NOC) monitoring solution that automates device failure detection, ticket creation, escalation, and incident management. Built with Python/Flask and PostgreSQL, it simulates real-world NOC operations for Summit Communications.

---

## Job Description (JD) Mapping

This project demonstrates mastery across all key NOC operations:

| JD Requirement | Implementation | Evidence |
|---|---|---|
| **Fault detection & reporting** | Automated ping-based monitoring; 3-strike failure threshold; device status tracking | `check_device()` in monitor.py creates tickets after 3 failures |
| **Ticket correlation** | Multi-device failures at same site trigger single Power/PSU ticket (correlation window: 60s) | `site_failures` dict + correlation logic in check_device() |
| **Escalation to responsible concern** | Severity-based escalation delays (Critical: 15s, High: 30s, Medium: 60s, Low: 120s); escalation alerts | `SEVERITY_ESCALATION` dict; `send_escalation_alert()` function |
| **Email alerts on escalation** | Email composition + SMTP integration (commented for safety; ready to activate) | `send_escalation_alert()` in monitor.py |
| **Call to client during night shift** | Simulated phone dialogue triggered between 22:00-06:00 UTC on escalation | `simulate_night_call()` in monitor.py |
| **SLA monitoring (within agreed SLA)** | Live SLA countdown timer on dashboard; color-coded (green/orange/red) | JavaScript timer in tickets.html; real-time updates |
| **Power issue detection & investigation** | Correlation logic identifies site-wide power outages; Power ticket created | Automatic correlation when ≥2 devices fail at same site |
| **Last Mile/field support** | Last Mile Check button runs remote ping test; results logged to ticket | `/ticket/<id>/lastmile` route in app.py |
| **Supports planned activity & maintenance** | Maintenance scheduling form; devices under maintenance are skipped during monitoring | `add_maintenance()`, `is_device_under_maintenance()` in db.py |
| **Dashboard awareness** | Real-time device status, power issues, ticket stats, SLA timers | Flask dashboard with live data + /api/stats endpoint |

---

## Architecture

### Core Components

1. **monitor.py** – Background service
   - Continuous device ping monitoring (10-second intervals)
   - Failure counting (3-strike escalation threshold)
   - Correlation logic for site-level power outages
   - Severity-based escalation with adjustable SLA windows
   - Email & night-shift call simulation

2. **db.py** – PostgreSQL interface
   - Ticket lifecycle management (create, escalate, close)
   - Maintenance window scheduling & lookup
   - Query helpers for dashboards

3. **app.py** – Flask web server
   - Dashboard (device status, power issues, stats)
   - Ticket viewer & management
   - Maintenance scheduling
   - Last Mile Check functionality
   - API endpoints (`/api/stats`)

4. **templates/** – Jinja2 HTML
   - `dashboard.html` – Overview + maintenance form + stats
   - `tickets.html` – Open ticket list with live SLA timers

5. **devices.json** – Device inventory
   - Each device has: name, IP, site, severity level
   - 6 devices across 2 sites for demo

6. **PostgreSQL** – Persistent backend
   - `tickets` table – ticket history, status, escalation
   - `maintenance_windows` table – planned downtime

---

## Features Implemented

### ✅ Feature 1: Email Alerts on Escalation
When a ticket is escalated (severity threshold exceeded), an alert is printed and can send email.
```python
send_escalation_alert(ticket_id, device, "Device Down")
# Prints: 🚨 ESCALATION ALERT with full context
# Email config ready: uncomment SMTP block to activate
```

### ✅ Feature 2: SLA Countdown Timer on Dashboard
Live clock on tickets page shows how long each ticket has been open.
- **Green** (<15s): Within SLA
- **Orange** (15-30s): Approaching breach
- **Red** (>30s): SLA breached
```javascript
// JavaScript updates every 1 second
sla-timer: calculates (now - created_at)
```

### ✅ Feature 3: Severity Levels & Per-Device SLA
Each device has a severity field that determines escalation delay:
- **Critical**: 15 seconds (routers, BRAS)
- **High**: 30 seconds (OLT)
- **Medium**: 60 seconds (access switches)
- **Low**: 120 seconds (default)

### ✅ Feature 4: Change Management (Maintenance Windows)
Schedule maintenance via web form. During maintenance, devices are skipped by the monitor.
```python
db.add_maintenance("Access-Switch-A", start, end, "Firmware upgrade")
# check_device() checks is_device_under_maintenance() and skips pings
```

### ✅ Feature 5: Night Shift Call Simulation
Between 22:00-06:00 UTC, escalation triggers a simulated phone call to the client.
```
📞 NIGHT SHIFT CALL INITIATED
   NOC Engineer: This is Summit NOC. We detected Core-Router-1 is down...
```

### ✅ Feature 6: Correlation Demonstration
When 2+ devices at the same site fail within 60 seconds, a single Power ticket is created instead of individual tickets.
```
*** CORRELATED POWER ISSUE at Dhaka-Site1 -> Ticket 42
```

### ✅ Feature 7: Dashboard Analytics
Ticket stats bar chart (via API) shows count by status (Open, Escalated, Closed).

### ✅ Feature 8: Interview-Ready Documentation
This README + screenshots document the full system for presentation.

---

## Setup & Running

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- `pip install flask psycopg2-binary pythonping`

### Database Setup
```bash
# Create database and user
createdb noc_watchtower
createuser noc_user -P  # password: noc_pass

# Initialize tables
python -c "import db; db.init_db()"
```

### Running the System

**Terminal 1: Start the monitor**
```bash
python monitor.py
```
Output: Continuous ping results, escalation alerts, night calls (if between 22:00-06:00 UTC)

**Terminal 2: Start the web dashboard**
```bash
python app.py
```
Access: http://127.0.0.1:5000

---

## Testing Scenarios

### Scenario 1: Single Device Failure & Escalation
1. Monitor runs and pings devices every 10 seconds
2. Access-Switch-A (Medium severity) fails 3 times → Ticket created
3. After 60 seconds → Escalated (SLA for Medium devices)
4. See alert in terminal + SLA timer turns red on dashboard

### Scenario 2: Power Correlation
1. Access-Switch-A and Access-Switch-B both fail (same site)
2. Both reach 3 failures within 60-second window
3. Single "Power-Dhaka-Site1" ticket created instead of two tickets
4. Demonstrates NOC intelligence

### Scenario 3: Maintenance Skip
1. Go to dashboard → Schedule Maintenance for Access-Switch-A
2. Set start/end times (use `datetime-local` picker)
3. Monitor now skips pinging that device → No ticket created
4. After maintenance window expires, monitoring resumes

### Scenario 4: Night Shift Alert (if running 22:00-06:00 UTC)
1. Configure hour check in code to simulate night hours
2. Escalate a ticket → See 📞 NIGHT SHIFT CALL in terminal
3. Demonstrates client notification capability

---

## Key Code Highlights

### Severity-Based Escalation
```python
SEVERITY_ESCALATION = {
    "Critical": 15,
    "High": 30,
    "Medium": 60,
    "Low": 120
}

# In escalation_worker:
delay = SEVERITY_ESCALATION.get(severity, 120)
if (now - created_at).total_seconds() > delay:
    db.escalate_ticket(ticket_id)
    send_escalation_alert(ticket_id, device, "Device Down")
```

### Correlation Logic
```python
site_failures[site] = [t for t in site_failures[site] if t > cutoff]
if len(site_failures[site]) >= 2:
    # Create Power ticket instead of individual device tickets
```

### SLA Timer (JavaScript)
```javascript
function updateTimers() {
    document.querySelectorAll('.sla-timer').forEach(el => {
        const diffSec = Math.floor((now - created) / 1000);
        el.textContent = `${Math.floor(diffSec/60)}m ${diffSec%60}s`;
        if (diffSec > 30) el.style.color = 'red';
        else if (diffSec > 15) el.style.color = 'orange';
    });
}
setInterval(updateTimers, 1000);
```

---

## Interview Points

1. **Automated Intelligence**: Correlation logic proves NOC automation expertise
2. **Real-Time Dashboard**: Live SLA timers show modern monitoring practices
3. **Severity Awareness**: Per-device SLA adaptation mirrors production systems
4. **Maintenance Integration**: Change management prevents false alarms during planned work
5. **Scalability**: PostgreSQL backend supports thousands of tickets; Flask serves concurrent users
6. **Production-Ready**: Email/SMS templates ready; just add credentials

---

## Future Enhancements

- [ ] SMS alerts via Twilio
- [ ] Slack/Teams integration for escalation
- [ ] Historical analytics (MTTR, ticket trends)
- [ ] Device grouping by criticality
- [ ] Automated remediation scripts (restart, failover)
- [ ] Multi-site dashboard aggregation

---

## File Structure

```
noc_watchtower/
├── app.py                  # Flask web server
├── monitor.py              # Monitoring background service
├── db.py                   # PostgreSQL functions
├── config.py               # Configuration (if needed)
├── devices.json            # Device inventory
├── templates/
│   ├── dashboard.html      # Main NOC view
│   └── tickets.html        # Ticket management
└── README.md               # This file
```

---

## License

Internal use – Summit Communications NOC Team

---

## Contact

**Created for**: NOC Interview Demonstration
**Tech Stack**: Python 3 • Flask • PostgreSQL • Bootstrap • Vanilla JS
**Demo Date**: 2026-08-12

---

**Quick Start Checklist:**
- [ ] PostgreSQL running
- [ ] Database initialized: `python -c "import db; db.init_db()"`
- [ ] Monitor started: `python monitor.py`
- [ ] Web server started: `python app.py`
- [ ] Dashboard open: http://127.0.0.1:5000
- [ ] Tickets page: http://127.0.0.1:5000/tickets
