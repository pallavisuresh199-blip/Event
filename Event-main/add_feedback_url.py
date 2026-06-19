"""
Migration script to add feedback_url column to activities table
Run this once to update your database
"""
from app import create_app
from extensions import db
from sqlalchemy import text

app = create_app()

with app.app_context():
    try:
        # Check if column already exists
        result = db.engine.execute(text("PRAGMA table_info(activities)"))
        columns = [row[1] for row in result]
        
        if 'feedback_url' in columns:
            print("ℹ️  Column feedback_url already exists")
        else:
            # Add feedback_url column to activities table
            db.engine.execute(text("ALTER TABLE activities ADD COLUMN feedback_url VARCHAR(500)"))
            print("✅ Successfully added feedback_url column to activities table")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nTrying alternative method...")
        try:
            # Alternative method using raw connection
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE activities ADD COLUMN feedback_url VARCHAR(500)"))
                conn.commit()
            print("✅ Successfully added feedback_url column using alternative method")
        except Exception as e2:
            print(f"❌ Alternative method also failed: {e2}")

