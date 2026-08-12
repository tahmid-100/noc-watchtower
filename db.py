import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    "dbname": "noc_watchtower",
    "user": "noc_user",
    "password": "noc_pass",
    "host": "localhost",
    "port": 5432
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id SERIAL PRIMARY KEY,
            device VARCHAR(100) NOT NULL,
            fault_type VARCHAR(200) NOT NULL,
            status VARCHAR(20) DEFAULT 'Open',
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
            escalated_at TIMESTAMPTZ,
            closed_at TIMESTAMPTZ,
            comments TEXT,
            escalation_level INTEGER DEFAULT 0
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS maintenance_windows (
            id SERIAL PRIMARY KEY,
            device VARCHAR(100) NOT NULL,
            start_time TIMESTAMPTZ NOT NULL,
            end_time TIMESTAMPTZ NOT NULL,
            reason VARCHAR(255)
        );
    """)
    conn.commit()
    cur.close()
    conn.close()

def create_ticket(device, fault_type):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO tickets (device, fault_type) VALUES (%s, %s) RETURNING id;",
        (device, fault_type)
    )
    ticket_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return ticket_id

def get_open_tickets():
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        "SELECT * FROM tickets WHERE status != 'Closed' ORDER BY created_at DESC;"
    )
    tickets = cur.fetchall()
    cur.close()
    conn.close()
    return tickets

def close_ticket(ticket_id, comments=""):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE tickets SET status='Closed', closed_at=CURRENT_TIMESTAMP, comments=%s WHERE id=%s;",
        (comments, ticket_id)
    )
    conn.commit()
    cur.close()
    conn.close()

def escalate_ticket(ticket_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE tickets SET status='Escalated', escalated_at=CURRENT_TIMESTAMP, escalation_level = escalation_level + 1 WHERE id=%s;",
        (ticket_id,)
    )
    conn.commit()
    cur.close()
    conn.close()

def get_ticket_by_device(device):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        "SELECT * FROM tickets WHERE device=%s AND status != 'Closed' ORDER BY created_at DESC LIMIT 1;",
        (device,)
    )
    ticket = cur.fetchone()
    cur.close()
    conn.close()
    return ticket

def add_maintenance(device, start, end, reason=""):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO maintenance_windows (device, start_time, end_time, reason) VALUES (%s, %s, %s, %s)",
        (device, start, end, reason)
    )
    conn.commit()
    cur.close()
    conn.close()

def is_device_under_maintenance(device):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM maintenance_windows WHERE device=%s AND start_time <= NOW() AND end_time >= NOW()",
        (device,)
    )
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result is not None 
