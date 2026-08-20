import sqlite3
import json

# Paths
DB_PATH = '../Persistence/emails.db'
THREADS_JSON_PATH = '../Persistence/threads.json'

# Load threads.json
with open(THREADS_JSON_PATH, 'r') as file:
    threads = json.load(file)

# Connect to DB
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Update subject for each thread
for thread in threads:
    thread_id = thread['id']
    subject = thread.get('subject', 'No Subject')  # fallback if no subject

    cursor.execute('''
        UPDATE emails
        SET subject = ?
        WHERE thread_id = ?
    ''', (subject, thread_id))

print("Subjects backfilled in the database.")

conn.commit()
conn.close()
