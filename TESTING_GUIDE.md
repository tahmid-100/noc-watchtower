# NOC Watchtower – Testing & Verification Guide

## Pre-Flight Checklist

✅ All features implemented without errors
✅ Code syntax verified 
✅ JSON validated
✅ Ready for testing

---

## Step-by-Step Testing

### 1. Database Setup (if not already done)
```bash
# Ensure PostgreSQL is running
# Create database
psql -U postgres -c "CREATE DATABASE noc_watchtower;"
psql -U postgres -c "CREATE USER noc_user WITH PASSWORD 'noc_pass';"
psql -U postgres -c "ALTER ROLE noc_user WITH CREATEDB;"

# Initialize tables
python -c "import db; db.init_db()"
# Should run without errors
```

### 2. Terminal 1: Start the Monitor
```bash
cd d:\noc_watchtower
python monitor.py
```

**Expected Output:**
```
NOC Watchtower starting (PostgreSQL backend)...
[OK] Core-Router-1 (127.0.0.1) is UP
[OK] Core-Router-2 (127.0.0.1) is UP
[FAIL] Access-Switch-A (192.168.99.99) DOWN - failures: 1
[OK] BRAS-1 (127.0.0.1) is UP
[OK] OLT-1 (192.168.88.88) is UP
[FAIL] Access-Switch-B (192.168.99.100) DOWN - failures: 1
...
```

**Monitor will:**
- Show repeating "FAIL" for Access-Switch-A and Access-Switch-B
- After 3 failures each (30 seconds), create individual tickets
- After ~60s total, show correlation: `*** CORRELATED POWER ISSUE at Dhaka-Site1 -> Ticket [ID]`
- After SLA timer (60s for Medium), show escalation:
  ```
  🚨 ESCALATED Ticket 1 for Access-Switch-A (severity: Medium)
  ==================================================
  🚨 ESCALATION ALERT – Ticket #1
  Device      : Access-Switch-A
  Fault       : Device Down - Last Mile/Network
  Time        : 2026-08-12 14:23:45 UTC
  Action      : Immediate investigation required
  ==================================================
  ```

### 3. Terminal 2: Start the Web Server
```bash
cd d:\noc_watchtower
python app.py
```

**Expected Output:**
```
 * Serving Flask app 'app'
 * Running on http://127.0.0.1:5000
```

### 4. Browser Testing

#### 4a. Dashboard View
**URL:** http://127.0.0.1:5000

**Verify:**
- [ ] Device Status table shows Access-Switch-A as "DOWN"
- [ ] Device Status shows Access-Switch-B as "DOWN"
- [ ] Device Status shows other devices as "UP"
- [ ] Power Issues section shows "Power-Dhaka-Site1" ticket
- [ ] Ticket Stats section shows counts (may be loading initially)

#### 4b. Tickets View
**URL:** http://127.0.0.1:5000/tickets

**Verify:**
- [ ] See one "Power-Dhaka-Site1" ticket OR two individual tickets (depends on timing)
- [ ] **SLA Timer Column** shows elapsed time (e.g., "0m 15s")
- [ ] Timer increments every second
- [ ] **Color Coding:**
  - Green: 0m 0s - 0m 15s
  - Orange: 0m 16s - 0m 30s  
  - Red: 0m 31s+

#### 4c. Maintenance Scheduling
**URL:** http://127.0.0.1:5000

1. Scroll to "Schedule Maintenance" section
2. Select "Access-Switch-A" from dropdown
3. Click "Start" field → Enter time 1 minute from now
4. Click "End" field → Enter time 5 minutes from now
5. Optional: Enter reason
6. Click "Schedule Maintenance"

**Verify:**
- [ ] Page reloads
- [ ] Return to monitor terminal
- [ ] **Access-Switch-A** no longer shows "[FAIL]" entries
- [ ] Instead shows: `[MAINT] Access-Switch-A – under maintenance, skipping`
- [ ] No new tickets created during maintenance window

#### 4d. Ticket Management
**On tickets page:**
1. Find a ticket (e.g., Power-Dhaka-Site1 or Access-Switch-A)
2. Enter closure reason in text field
3. Click "Close" button

**Verify:**
- [ ] Ticket disappears from "Open Tickets" list
- [ ] Status changed to "Closed" in database
- [ ] Device returns to "UP" on dashboard (if actually reachable)

**Last Mile Check:**
1. Click "Last Mile" button on any ticket
2. Wait 5 seconds

**Verify:**
- [ ] Page reloads
- [ ] Ticket comments updated with ping result
- [ ] Shows "REPLY FROM 127.0.0.99" or "General failure (GENERAL_FAILURE)" depending on IP

---

## Feature Verification Checklist

### ✅ Feature 1: Email Alerts
- [ ] Monitor terminal shows `🚨 ESCALATION ALERT` block when ticket escalates
- [ ] Alert contains: Ticket ID, Device, Fault, Time, Action
- [ ] Email commented-out code is present in `send_escalation_alert()` function

### ✅ Feature 2: SLA Countdown Timer
- [ ] SLA Timer column visible on tickets page
- [ ] Timer text updates every second (visible increment)
- [ ] Color changes: Green → Orange → Red as timer progresses
- [ ] Shows format: "0m 15s" (minutes and seconds)

### ✅ Feature 3: Severity Levels
- [ ] Devices have severity field in devices.json (check file)
- [ ] Core-Router (Critical) escalates faster than Access-Switch (Medium)
- [ ] Monitor shows severity in escalation message: `(severity: Critical)` or `(severity: Medium)`
- [ ] SEVERITY_ESCALATION dict in monitor.py: Critical=15s, High=30s, Medium=60s, Low=120s

### ✅ Feature 4: Maintenance Windows
- [ ] Maintenance form appears on dashboard
- [ ] Can select device and datetime range
- [ ] During maintenance window, monitor shows "[MAINT]" instead of pinging
- [ ] Device skipped during window, no tickets created
- [ ] After window expires, monitoring resumes

### ✅ Feature 5: Night Shift Call Simulation
- To test: Edit `simulate_night_call()` in monitor.py
  ```python
  # Change: if 22 <= now.hour or now.hour < 6:
  # To: if 10 <= now.hour or now.hour < 22:  # for daytime testing
  ```
- [ ] When escalation occurs, terminal shows:
  ```
  📞 NIGHT SHIFT CALL INITIATED
     Calling client...
     Client: Hello?
     NOC Engineer: This is Summit NOC...
  ```

### ✅ Feature 6: Correlation Demo
- [ ] When both Access-Switch-A and Access-Switch-B fail within 60 seconds:
- [ ] Monitor shows: `*** CORRELATED POWER ISSUE at Dhaka-Site1 -> Ticket [ID]`
- [ ] Single Power ticket created, NOT two individual tickets
- [ ] Verify in tickets page: Power-Dhaka-Site1 exists

### ✅ Feature 7: Dashboard Analytics
- [ ] Ticket Stats section on dashboard shows counts
- [ ] Format: "Open: X ticket(s)", "Escalated: Y ticket(s)", etc.
- [ ] Dynamically fetches from `/api/stats` API
- [ ] Updates as tickets change status

### ✅ Feature 8: README.md Documentation
- [ ] README.md exists in project root
- [ ] Contains JD mapping table (8 requirements ↔ implementations)
- [ ] Lists all 8 features with code examples
- [ ] Setup instructions and testing scenarios included
- [ ] Interview-ready: full architecture explanation

---

## Expected Timeline

| Time | Event | Terminal | Evidence |
|------|-------|----------|----------|
| 0:00 | Start monitor | Monitor | "[OK]/[FAIL]" messages every 10s |
| 0:30 | Switch failures reach 3 | Monitor | `*** TICKET X created for Access-Switch-A/B` |
| 1:00 | Power correlation triggers | Monitor | `*** CORRELATED POWER ISSUE...` |
| 1:00 | Dashboard shows tickets | Browser | Tickets visible on tickets page |
| 1:00-1:30 | SLA timer counts up | Browser | Timer: "0m 0s" → "0m 30s", color shifts orange |
| 2:00 | Medium device escalates | Monitor | `🚨 ESCALATED Ticket X for Access-Switch-A (severity: Medium)` |
| 2:00 | Escalation alert & call | Monitor | Full alert block + night call (if time configured) |

---

## Troubleshooting

### No "[FAIL]" messages in monitor
- **Issue**: Monitor connecting to IPs successfully
- **Fix**: These unreachable IPs should fail. Verify IPs in devices.json:
  - 127.0.0.1, 192.168.99.99, 192.168.99.100, 192.168.88.88 should be unreachable
  - They'll timeout after 1 second each

### Tickets not appearing on dashboard
- **Issue**: Database connection problem
- **Fix**: 
  ```bash
  psql -U noc_user -d noc_watchtower -c "SELECT * FROM tickets;"
  ```
  Should return tickets if monitor is working

### "No open tickets" on tickets page after 2+ minutes
- **Issue**: Might be closed or power ticket created instead
- **Fix**: Check dashboard Power Issues section

### Maintenance schedule not working
- **Issue**: DateTime format incorrect
- **Fix**: Use browser's datetime-local picker (don't type manually)
- **Verify**: 
  ```bash
  psql -U noc_user -d noc_watchtower -c "SELECT * FROM maintenance_windows;"
  ```

### Email not sending
- **Intended behavior**: Code is commented for safety
- **To activate**: Uncomment SMTP block in `send_escalation_alert()`
- **Credentials needed**: Gmail app password (not regular password)

---

## Demo for Interviews

### 5-Minute Overview Script

1. **Show monitor.py running** (30s)
   - "Watch the monitor pinging devices every 10 seconds"
   - Point out [OK] and [FAIL] messages
   - Explain 3-strike threshold

2. **Show dashboard** (30s)
   - "Device status in real-time"
   - "Power correlation detected – one ticket instead of multiple"
   - Explain severity impact on SLA

3. **Show tickets page** (2 min)
   - "Live SLA timers, updating every second"
   - "Color coding: green → orange → red as we approach SLA breach"
   - "After 60 seconds for Medium device, escalation happens"
   - Point to terminal: escalation alert appears

4. **Show maintenance form** (1 min)
   - "Schedule maintenance to prevent false alarms"
   - "Watch device get skipped in monitor"

5. **Wrap-up** (1 min)
   - "Production-ready system: email templates ready, database backed, scalable"
   - "All 8 JD requirements demonstrated"

---

## Quick Commands

```bash
# Check PostgreSQL connection
psql -U noc_user -d noc_watchtower -c "SELECT COUNT(*) FROM tickets;"

# View all tickets
psql -U noc_user -d noc_watchtower -c "SELECT id, device, status, created_at FROM tickets ORDER BY created_at DESC;"

# View maintenance windows
psql -U noc_user -d noc_watchtower -c "SELECT * FROM maintenance_windows WHERE end_time > NOW();"

# Clear all tickets (if needed)
psql -U noc_user -d noc_watchtower -c "TRUNCATE TABLE tickets; TRUNCATE TABLE maintenance_windows;"

# Run syntax check
python -m py_compile monitor.py db.py app.py

# View logs (last 20 lines of monitor output)
# (run in separate terminal)
```

---

**All features are implemented and ready for testing!**
