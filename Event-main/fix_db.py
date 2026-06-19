import sqlite3
import os

db_path = 'club_activity.db'
print(f"Checking database at: {os.path.abspath(db_path)}")

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check columns
    cursor.execute("PRAGMA table_info(users)")
    columns = [info[1] for info in cursor.fetchall()]
    print(f"Current columns in 'users' table: {columns}")
    
    added = False
    if 'security_question' not in columns:
        print("Adding 'security_question' column...")
        cursor.execute("ALTER TABLE users ADD COLUMN security_question VARCHAR(255)")
        added = True
        
    if 'security_answer' not in columns:
        print("Adding 'security_answer' column...")
        cursor.execute("ALTER TABLE users ADD COLUMN security_answer VARCHAR(255)")
        added = True
        
    if added:
        conn.commit()
        print("Database schema updated successfully.")
    else:
        print("Columns already exist.")
        
    conn.close()
except Exception as e:
    print(f"Error updating database: {e}")
