# Quick Start – Run NOC Watchtower Now

## 1-Minute Setup

### Step 1: Verify PostgreSQL Connection
```bash
cd d:\noc_watchtower
python -c "import db; db.init_db()"
# Should complete without errors
```

### Step 2: Terminal 1 – Start Monitor
```bash
python monitor.py
```

Expected output:
```
NOC Watchtower starting (PostgreSQL backend)...
[OK] Core-Router-1 (127.0.0.1) is UP
[FAIL] Access-Switch-A (192.168.99.99) DOWN - failures: 1
...
```

### Step 3: Terminal 2 – Start Web Server
```bash
python app.py
```

Expected output:
```
 * Serving Flask app 'app'
 * Running on http://127.0.0.1:5000
```

### Step 4: Open Browser
**http://127.0.0.1:5000**

---

## What to Expect (Timeline)

| Time | What Happens |
|------|--------------|
| 0:00 | Monitor starts pinging devices |
| 0:00-0:30 | Access switches show [FAIL] (repeating) |
| 0:30 | After 3 failures each → Tickets created |
| 1:00 | Power correlation triggers → `*** CORRELATED POWER ISSUE` |
| 1:00 | Dashboard shows tickets |
| 1:00+ | Tickets page shows SLA timers incrementing (green→orange→red) |
| 2:00 | Medium device escalates → `🚨 ESCALATED` alert in terminal |

---

## Key Demo Points

1. **Monitor Terminal** – Shows real-time device status + escalation alerts
2. **Dashboard** – Live device status, power issues, ticket stats
3. **Tickets Page** – SLA timers ticking in real-time with color changes
4. **Maintenance Form** – Schedule downtime to prevent false alarms

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "No module named psycopg2" | Run: `pip install psycopg2-binary` |
| "FATAL: database does not exist" | Initialize: `python -c "import db; db.init_db()"` |
| "Connection refused" | Start PostgreSQL service |
| No SLA timer in browser | Hard refresh (Ctrl+Shift+R) or clear cache |
| Maintenance not working | Use browser's datetime-local picker, not manual input |

---

## Feature Showcase (5 Minutes)

1. **Monitor Running** (point to Terminal 1)
   - "Watch the continuous ping monitoring"
   - Wait for [FAIL] messages to appear

2. **Dashboard** (show browser)
   - "Device status updates in real-time"
   - "Power correlation: one ticket instead of multiple"

3. **SLA Timers** (go to /tickets)
   - "Color-coded SLA status"
   - Show timer incrementing (refresh page if needed)
   - Point to severity impact: "Medium devices wait 60s"

4. **Escalation Alert** (wait 1-2 minutes)
   - Point back to Terminal 1
   - "When SLA threshold exceeded → Escalation alert!"

5. **Maintenance** (back to Dashboard)
   - "Schedule downtime, monitor stops creating false alarms"

---

## Database Queries (Optional)

View tickets:
```bash
psql -U noc_user -d noc_watchtower -c "SELECT id, device, status, created_at FROM tickets ORDER BY id DESC;"
```

View maintenance windows:
```bash
psql -U noc_user -d noc_watchtower -c "SELECT device, start_time, end_time FROM maintenance_windows;"
```

---

## Stopping the Demo

1. Press **Ctrl+C** in Terminal 1 (monitor)
2. Press **Ctrl+C** in Terminal 2 (Flask server)
3. Data persists in PostgreSQL (can re-run anytime)

---

## Files to Review Before Presentation

- ✅ [README.md](README.md) – Full architecture & JD mapping
- ✅ [monitor.py](monitor.py) – Core monitoring logic (lines 16, 25, 54, 102-139)
- ✅ [templates/tickets.html](templates/tickets.html) – SLA timer JavaScript (lines 54-70)
- ✅ [templates/dashboard.html](templates/dashboard.html) – Maintenance form (lines 52-88)

---

## Questions You Might Get

**Q: Why use severity instead of fixed SLA?**  
A: Real NOCs have different response times per device importance. Critical routers escalate faster than access switches.

**Q: How does correlation work?**  
A: When 2+ devices at the same site fail within 60 seconds, we assume a site-level issue (power/cooling) instead of individual device faults.

**Q: Can this scale to 1000+ devices?**  
A: Yes. PostgreSQL handles millions of records. For 1000+ devices, add connection pooling (pgBouncer) and scale the Flask server with a load balancer.

**Q: How do you prevent email spam?**  
A: Email code is commented out. Only send when intentionally activated with real credentials. Can add rate limiting if needed.

---

**Everything is ready. Just run and enjoy! 🚀**
