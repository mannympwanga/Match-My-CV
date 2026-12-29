import sqlite3

def get_conn():
    conn = sqlite3.connect("matcher.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    conn.execute("""
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company TEXT,
        job_title TEXT,
        score INTEGER,
        status TEXT DEFAULT 'Saved',
        job_text TEXT,
        result_json TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    conn.commit()
    conn.close()

def save_application(company, job_title, score, job_text, result_json):
    init_db()
    conn = get_conn()
    conn.execute("INSERT INTO applications (company, job_title, score, job_text, result_json) VALUES (?, ?, ?, ?, ?)",
                 (company, job_title, score, job_text, result_json))
    conn.commit()
    conn.close()

def get_all():
    init_db()
    conn = get_conn()
    rows = conn.execute("SELECT * FROM applications ORDER BY score DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_status(app_id, status):
    conn = get_conn()
    conn.execute("UPDATE applications SET status=? WHERE id=?", (status, app_id))
    conn.commit()
    conn.close()

def delete_app(app_id):
    conn = get_conn()
    conn.execute("DELETE FROM applications WHERE id=?", (app_id,))
    conn.commit()
    conn.close()

def clear_all():
    init_db()
    conn = get_conn()
    conn.execute("DELETE FROM applications")
    conn.commit()
    conn.close()