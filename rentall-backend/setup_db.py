import os
import psycopg2
from dotenv import load_dotenv

# override=True forces Python to ignore cached variables and read the actual .env file
load_dotenv(override=True)

# Print the host to prove what Python is actually seeing
print(f"Attempting to connect to: {os.getenv('DB_HOST')}")

db_params = {
    "host" : os.getenv("DB_HOST"),
    "port" : os.getenv("DB_PORT"),
    "user" : os.getenv("DB_USER"),
    "database" : os.getenv("DB_NAME"),
    "password" : os.getenv("DB_PASSWORD")
}

conn = None
# ... the rest of your try/except block remains exactly the same ...

try:
    with psycopg2.connect(**db_params) as conn:
        with conn.cursor() as cur:
            drop_tables = """
            DROP TABLE IF EXISTS 
                rentals, items, users CASCADE;
                """
            create_user_table = """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                name VARCHAR(100) NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                role VARCHAR(20) NOT NULL DEFAULT 'customer');
                """
            
            create_items_table = """
            CREATE TABLE IF NOT EXISTS items(
                id SERIAL PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                category VARCHAR(255) NOT NULL,
                location VARCHAR(255) NOT NULL,
                daily_rate NUMERIC(10, 4) NOT NULL CHECK (daily_rate > 0),
                status VARCHAR(255) NOT NULL DEFAULT 'available');
                """

            create_rentals_table = """
            CREATE TABLE rentals (
                id SERIAL PRIMARY KEY,
                item_id INTEGER REFERENCES items(id),
                user_id INTEGER REFERENCES users(id),
                start_date DATE NOT NULL,
                expected_return_date DATE NOT NULL,
                actual_return_date DATE,
                status VARCHAR DEFAULT 'active');
            """
            cur.execute(drop_tables)
            cur.execute(create_user_table)
            cur.execute(create_items_table)
            cur.execute(create_rentals_table)

            print("Tables created successfully! The transaction will now auto-commit.")

except psycopg2.Error as e:
    print(f"Database error: {e}")

finally:
    if conn is not None and not conn.closed:
        conn.close()
        print("Database connection cleanly closed")