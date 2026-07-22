import sqlite3
import pandas as pd
from pathlib import Path

# Setup paths relative to script location
SCRIPT_DIR = Path(__file__).resolve().parent
DB_PATH = SCRIPT_DIR.parents[1] / "data" / "toxic_chat.db"
MESSAGES_CSV = SCRIPT_DIR / "fact_messages.csv"
USERS_CSV = SCRIPT_DIR / "dim_users.csv"

def main():
    if not DB_PATH.exists():
        print(f"Error: Database not found at {DB_PATH.resolve()}")
        return

    conn = sqlite3.connect(DB_PATH)

    print("Exporting messages to fact_messages.csv...")
    messages_df = pd.read_sql_query("SELECT * FROM messages", conn)
    messages_df.to_csv(MESSAGES_CSV, index=False)
    print(f"Exported {len(messages_df)} messages rows.")

    print("Exporting users to dim_users.csv...")
    users_df = pd.read_sql_query("SELECT * FROM users", conn)
    users_df.to_csv(USERS_CSV, index=False)
    print(f"Exported {len(users_df)} users rows.")

    conn.close()
    print("Power BI CSV exports completed successfully!")

if __name__ == "__main__":
    main()
