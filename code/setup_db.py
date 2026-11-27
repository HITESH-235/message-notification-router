import pandas as pd
import sqlite3
import os
import glob

def main():
    dataset_dir = "dataset"
    db_path = "whatsapp_data.db"
    
    if not os.path.exists(dataset_dir):
        print(f"Error: {dataset_dir} not found.")
        return
        
    print(f"Creating database at {db_path}...")
    conn = sqlite3.connect(db_path)
    
    csv_files = glob.glob(os.path.join(dataset_dir, "*.csv"))
    
    for file_path in csv_files:
        table_name = os.path.basename(file_path).replace(".csv", "")
        print(f"Loading {table_name} into database...")
        
        try:
            df = pd.read_csv(file_path)
            # Use 'replace' to overwrite the table if it already exists
            df.to_sql(table_name, conn, if_exists="replace", index=False)
            print(f"  Successfully loaded {len(df)} rows into '{table_name}' table.")
        except Exception as e:
            print(f"  Failed to load {table_name}: {e}")

    # Add useful indexes to speed up future queries
    print("Creating indexes on primary and foreign keys...")
    cursor = conn.cursor()
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_users_id ON users(user_id);",
        "CREATE INDEX IF NOT EXISTS idx_messages_id ON messages(message_id);",
        "CREATE INDEX IF NOT EXISTS idx_messages_user_id ON messages(user_id);",
        "CREATE INDEX IF NOT EXISTS idx_groups_id ON groups(group_id);",
        "CREATE INDEX IF NOT EXISTS idx_group_members_group_user ON group_members(group_id, user_id);",
        "CREATE INDEX IF NOT EXISTS idx_business_id ON business_accounts(business_id);",
        "CREATE INDEX IF NOT EXISTS idx_user_business_hist ON user_business_history(user_id, business_id);",
        "CREATE INDEX IF NOT EXISTS idx_history_user_id ON message_history(user_id);",
        "CREATE INDEX IF NOT EXISTS idx_history_sender_id ON message_history(sender_user_id);",
        "CREATE INDEX IF NOT EXISTS idx_history_group_id ON message_history(group_id);",
        "CREATE INDEX IF NOT EXISTS idx_events_msg_user ON message_events(message_id, user_id);"
    ]
    
    for query in indexes:
        try:
            cursor.execute(query)
        except Exception as e:
            print(f"  Error creating index: {e}")
            
    conn.commit()
    conn.close()
    print("Database setup complete.")

if __name__ == "__main__":
    main()
