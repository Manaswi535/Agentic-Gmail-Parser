import sqlite3

conn = sqlite3.connect('../Persistence/emails.db')
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(emails)")
for row in cursor.fetchall():
    print(row)

conn.close()
