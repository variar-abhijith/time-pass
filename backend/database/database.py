
import sqlite3
from config import DATABASE_DIR, DATABASE_PATH

# Ensure database directory exists
DATABASE_DIR.mkdir(parents=True, exist_ok=True)


def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    # Enable foreign key constraints
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    connection = get_db_connection()

    try:
        # Existing procurement requests table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                request_id TEXT PRIMARY KEY,
                requester TEXT NOT NULL,
                department TEXT NOT NULL,
                vendor_name TEXT,
                amount REAL NOT NULL CHECK(amount > 0),
                currency TEXT NOT NULL DEFAULT 'INR',
                category TEXT,
                description TEXT,
                submitted_at TEXT NOT NULL,
                status TEXT NOT NULL,
                missing_fields TEXT NOT NULL DEFAULT '[]',
                summary TEXT
            )
        """)

        # Add approval metadata to existing databases.
        existing_columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(requests)"
            ).fetchall()
        }

        if "decided_by" not in existing_columns:
            connection.execute("""
                ALTER TABLE requests
                ADD COLUMN decided_by TEXT
            """)

        if "decided_at" not in existing_columns:
            connection.execute("""
                ALTER TABLE requests
                ADD COLUMN decided_at TEXT
            """)

        # New audit log table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                event_id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                description TEXT,
                created_at TEXT NOT NULL,

                FOREIGN KEY (request_id)
                    REFERENCES requests(request_id)
                    ON DELETE RESTRICT
            )
        """)

        # Improve history lookup performance
        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_audit_logs_request_id
            ON audit_logs(request_id)
        """)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
