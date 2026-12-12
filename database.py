import sqlite3

def get_db():
    conn = sqlite3.connect('chat_history.db', check_same_thread=False)
    # check_same_thread=False 是 FastAPI 多线程环境下的必需参数，防止线程冲突
    conn.row_factory = sqlite3.Row 
    return conn

def init_db():
    conn = get_db()
    try:
        with conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL
                )
            ''')
    finally:
        conn.close()

def save_message(role, content):
    conn = get_db()
    try:
        with conn:
            conn.execute('INSERT INTO messages (role, content) VALUES (?, ?)', (role, content))
    finally:
        conn.close()

def get_recent_messages(limit=6):
    conn = get_db()
    try:
        with conn:
            rows = conn.execute('SELECT role, content FROM messages ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
            rows.reverse()
            return [{"role": row["role"], "content": row["content"]} for row in rows]
    finally:
        conn.close()