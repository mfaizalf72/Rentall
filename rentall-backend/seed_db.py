import os
import psycopg2
from dotenv import load_dotenv

# Force load the .env file to ensure it grabs your credentials
load_dotenv(override=True)

def seed_database():
    conn = None
    try:
        # Pull the individual variables from your .env file
        db_user = os.getenv("DB_USER")
        db_password = os.getenv("DB_PASSWORD")
        db_host = os.getenv("DB_HOST")
        db_port = os.getenv("DB_PORT")
        db_name = os.getenv("DB_NAME")
        
        print(f"Connecting to database at {db_host}...")
        
        # Pass them directly into psycopg2
        conn = psycopg2.connect(
            user=db_user,
            password=db_password,
            host=db_host,
            port=db_port,
            dbname=db_name
        )
        cursor = conn.cursor()

        # Write the INSERT query using parameterized %s to prevent SQL injection
        insert_query = """
            INSERT INTO items (name, category, location, daily_rate)
            VALUES (%s, %s, %s, %s)
            RETURNING id;
        """
        
        # The data we want to inject for the AI to find
        item_data = ("Water Pump", "Construction", "Warehouse A", 45.00)

        # Execute the query
        cursor.execute(insert_query, item_data)
        
        # Fetch the newly generated ID just to confirm it worked
        new_item_id = cursor.fetchone()[0]
        
        # Commit the transaction to save it to the cloud
        conn.commit()
        print(f"Success! Inserted 'Water Pump' into the cloud database with ID: {new_item_id}")

    except Exception as e:
        print(f"An error occurred: {e}")
        # Rollback the transaction if something fails so the database doesn't get stuck
        if conn:
            conn.rollback()
            
    finally:
        # Cleanly close the cursor and connection
        if conn:
            cursor.close()
            conn.close()
            print("Database connection closed cleanly.")

if __name__ == "__main__":
    seed_database()