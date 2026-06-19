from app import create_app
from extensions import db
from sqlalchemy import text

app = create_app()
with app.app_context():
    try:
        # Using raw SQL to check and add columns
        print("Checking database schema...")
        with db.engine.connect() as conn:
            # Check existing columns
            result = conn.execute(text("PRAGMA table_info(users)"))
            columns = [row[1] for row in result.fetchall()]
            print(f"Columns: {columns}")
            
            added = False
            if 'security_question' not in columns:
                print("Adding security_question...")
                conn.execute(text("ALTER TABLE users ADD COLUMN security_question VARCHAR(255)"))
                added = True
            
            if 'security_answer' not in columns:
                print("Adding security_answer...")
                conn.execute(text("ALTER TABLE users ADD COLUMN security_answer VARCHAR(255)"))
                added = True
            
            if added:
                conn.commit()
                print("Database update complete!")
            else:
                print("Database already has the required columns.")
                
    except Exception as e:
        print(f"Error: {e}")
