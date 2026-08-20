import sqlite3

# Connect to the SQLite database
conn = sqlite3.connect('Persistence/database.db')
cursor = conn.cursor()

# Create the summaries table
cursor.execute('''
CREATE TABLE IF NOT EXISTS summaries (
    thread_id TEXT PRIMARY KEY,
    subject TEXT,
    snippet TEXT,
    summary TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
''')

conn.commit()
conn.close()
print("Database setup completed!")
 
