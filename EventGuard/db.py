
import sqlite3
import pandas as pd

from pathlib import Path

DB_PATH = Path(__file__).parent / "eventguard.db"


def get_connection():
    return sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )


def init_db():
    """Create database tables if they do not exist."""

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS clean_registrations (
                reg_id TEXT PRIMARY KEY,
                attendee_name TEXT NOT NULL,
                email TEXT NOT NULL,
                ticket_type TEXT NOT NULL,
                amount REAL NOT NULL,
                submitted_at TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS quarantine_registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reg_id TEXT,
                attendee_name TEXT,
                email TEXT,
                ticket_type TEXT,
                raw_amount TEXT,
                submitted_at TEXT,
                reject_reason TEXT NOT NULL,
                detected_at TEXT NOT NULL
            )
        """)


def fetch_existing_reg_ids() -> set[str]:
    """Fetch all previously stored clean registration IDs."""

    init_db()

    with get_connection() as conn:

        cursor = conn.execute("""
            SELECT reg_id
            FROM clean_registrations
        """)

        return {
            row[0]
            for row in cursor.fetchall()
            if row[0]
        }


def save_batch_results(
    clean_df: pd.DataFrame,
    quarantine_df: pd.DataFrame
):
    """Save clean and rejected records to SQLite."""

    init_db()

    with get_connection() as conn:

        # Save clean registrations
        if not clean_df.empty:

            clean_rows = [
                (
                    str(row["reg_id"]),
                    str(row["attendee_name"]),
                    str(row["email"]),
                    str(row["ticket_type"]),
                    float(row["amount"]),
                    str(row["submitted_at"])
                )
                for _, row in clean_df.iterrows()
            ]

            conn.executemany("""
                INSERT OR IGNORE INTO clean_registrations (
                    reg_id,
                    attendee_name,
                    email,
                    ticket_type,
                    amount,
                    submitted_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, clean_rows)

        # Save quarantine records
        if not quarantine_df.empty:

            quarantine_rows = [
                (
                    str(row["reg_id"]) if pd.notna(row["reg_id"]) else None,
                    str(row["attendee_name"]) if pd.notna(row["attendee_name"]) else None,
                    str(row["email"]) if pd.notna(row["email"]) else None,
                    str(row["ticket_type"]) if pd.notna(row["ticket_type"]) else None,
                    str(row["raw_amount"]) if pd.notna(row["raw_amount"]) else None,
                    str(row["submitted_at"]) if pd.notna(row["submitted_at"]) else None,
                    str(row["reject_reason"]),
                    str(row["detected_at"])
                )
                for _, row in quarantine_df.iterrows()
            ]

            conn.executemany("""
                INSERT INTO quarantine_registrations (
                    reg_id,
                    attendee_name,
                    email,
                    ticket_type,
                    raw_amount,
                    submitted_at,
                    reject_reason,
                    detected_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, quarantine_rows)


def load_dashboard_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load persisted records for dashboard."""

    init_db()

    with get_connection() as conn:

        clean_df = pd.read_sql_query("""
            SELECT *
            FROM clean_registrations
            ORDER BY submitted_at DESC
        """, conn)

        quarantine_df = pd.read_sql_query("""
            SELECT *
            FROM quarantine_registrations
            ORDER BY detected_at DESC
        """, conn)

    return clean_df, quarantine_df


def get_database_stats() -> dict:
    """Return database summary metrics."""

    init_db()

    with get_connection() as conn:

        clean_count = conn.execute("""
            SELECT COUNT(*)
            FROM clean_registrations
        """).fetchone()[0]

        quarantine_count = conn.execute("""
            SELECT COUNT(*)
            FROM quarantine_registrations
        """).fetchone()[0]

        duplicate_count = conn.execute("""
            SELECT COUNT(*)
            FROM quarantine_registrations
            WHERE reject_reason = 'DUPLICATE_REGISTRATION_ID'
        """).fetchone()[0]

    return {
        "total_clean": clean_count,
        "total_quarantine": quarantine_count,
        "total_duplicates": duplicate_count
    }
