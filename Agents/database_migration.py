#!/usr/bin/env python3
"""
Database Migration Script
This script fixes the database schema to use 'timestamp' instead of 'ts'
Run this once to fix your existing database
"""

import os
import sqlite3
import shutil
from datetime import datetime

DB_PATH = "../Persistence/database.db"

def backup_database():
    """Create a backup of the existing database"""
    if os.path.exists(DB_PATH):
        backup_path = DB_PATH.replace(".db", f"_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
        shutil.copy2(DB_PATH, backup_path)
        print(f"✅ Database backed up to: {backup_path}")
        return backup_path
    return None

def migrate_database():
    """Migrate database schema from 'ts' to 'timestamp' column"""
    print("🔄 Starting database migration...")
    
    # Create backup first
    backup_path = backup_database()
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check current schema
        cursor.execute("PRAGMA table_info(summaries)")
        columns = cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        print(f"📋 Current schema: {column_names}")
        
        if 'ts' in column_names and 'timestamp' not in column_names:
            print("🔧 Migrating 'ts' column to 'timestamp'...")
            
            # Create new table with correct schema
            cursor.execute("""
                CREATE TABLE summaries_new (
                    thread_id TEXT PRIMARY KEY,
                    subject TEXT,
                    snippet TEXT,
                    summary TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Copy data from old table to new table
            cursor.execute("""
                INSERT INTO summaries_new (thread_id, subject, snippet, summary, timestamp)
                SELECT thread_id, subject, snippet, summary, ts FROM summaries
            """)
            
            # Drop old table and rename new table
            cursor.execute("DROP TABLE summaries")
            cursor.execute("ALTER TABLE summaries_new RENAME TO summaries")
            
            conn.commit()
            print("✅ Migration completed successfully!")
            
        elif 'timestamp' in column_names:
            print("✅ Database already has correct schema - no migration needed")
            
        else:
            print("🆕 Creating new database with correct schema...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS summaries (
                    thread_id TEXT PRIMARY KEY,
                    subject TEXT,
                    snippet TEXT,
                    summary TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            print("✅ New database created!")
        
        # Verify final schema
        cursor.execute("PRAGMA table_info(summaries)")
        columns = cursor.fetchall()
        final_column_names = [col[1] for col in columns]
        print(f"📋 Final schema: {final_column_names}")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Migration error: {e}")
        if backup_path:
            print(f"🔄 Restoring backup from: {backup_path}")
            shutil.copy2(backup_path, DB_PATH)
        return False

def clean_invalid_data():
    """Clean up any invalid data that might be causing issues"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        print("🧹 Cleaning invalid data...")
        
        # Remove entries with empty or null thread_id
        cursor.execute("DELETE FROM summaries WHERE thread_id IS NULL OR thread_id = ''")
        deleted_count = cursor.rowcount
        
        if deleted_count > 0:
            print(f"🗑️ Removed {deleted_count} invalid entries")
        else:
            print("✅ No invalid data found")
        
        conn.commit()
        conn.close()
        
    except Exception as e:
        print(f"⚠️ Error cleaning data: {e}")

def main():
    print("🔧 Database Migration Tool")
    print("=" * 40)
    
    # Ensure Persistence directory exists
    db_dir = os.path.dirname(DB_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
        print(f"📁 Created directory: {db_dir}")
    
    # Run migration
    success = migrate_database()
    
    if success:
        # Clean up invalid data
        clean_invalid_data()
        
        print("\n🎉 Migration completed successfully!")
        print("✅ Your database is now ready for the updated GmailSupervisor")
        print("🚀 You can now run GmailSupervisor.py")
    else:
        print("\n❌ Migration failed!")
        print("Please check the error messages above")

if __name__ == "__main__":
    main()