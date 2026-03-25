import sqlite3

def init_db(db_path="metadata.db"):
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS video_metadata (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            input_path TEXT,
            output_path TEXT,
            fps INTEGER,
            width INTEGER,
            height INTEGER,
            frame_count INTEGER,
            duration REAL,
            status TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def write_metadata(item):
    conn = sqlite3.connect("metadata.db")
    conn.execute("PRAGMA journal_mode=WAL;")

    conn.execute("""
        INSERT INTO video_metadata
        (input_path, output_path, fps,frame_count,duration, width, height, status)
        VALUES (?, ?, ?, ?, ?, ?,?,?)
    """, (
        item.get("input_path"),
        item.get("output_path"),
        item.get("fps"),
        item.get("frame_count"),
        item.get("duration"),
        item.get("width"),
        item.get("height"),
        item.get("status"),
    ))

    conn.commit()
    conn.close()