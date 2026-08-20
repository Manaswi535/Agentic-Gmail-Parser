import os
import json
import sqlite3

def initialize_database(db_path="../Persistence/emails.db"):
    """
    Create SQLite database and emails table if not exists.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS emails (
            thread_id TEXT PRIMARY KEY,
            snippet TEXT,
            history_id TEXT
        )
    """)
    conn.commit()
    conn.close()
    print(f"Database initialized at {db_path}")

def parse_threads(json_path="../Persistence/threads.json"):
    """
    Parse threads.json and store data into SQLite database.
    """
    db_path = "../Persistence/emails.db"
    initialize_database(db_path)

    # Load threads from JSON
    with open(json_path, "r") as file:
        threads = json.load(file)

    # Insert data into DB
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    for thread in threads:
        thread_id = thread.get("id", "")
        snippet = thread.get("snippet", "")
        history_id = thread.get("historyId", "")

        print(f"Inserting Thread ID: {thread_id}")
        try:
            cursor.execute("""
                INSERT OR REPLACE INTO emails (thread_id, snippet, history_id)
                VALUES (?, ?, ?)
            """, (thread_id, snippet, history_id))
        except sqlite3.IntegrityError as e:
            print(f" Error inserting thread {thread_id}: {e}")

    conn.commit()
    conn.close()
    print(" All threads inserted into database.")

if __name__ == "__main__":
    parse_threads()
