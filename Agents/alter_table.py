import sqlite3

conn = sqlite3.connect('../Persistence/emails.db')
cursor = conn.cursor()

# Add subject column if it doesn’t exist
cursor.execute("ALTER TABLE emails ADD COLUMN subject TEXT")

print("Added subject column to emails table.")

conn.commit()
conn.close()
