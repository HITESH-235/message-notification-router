import sqlite3
import pandas as pd
import json
from config import Config

class ContextRetriever:
    def __init__(self, db_path=None):
        self.db_path = db_path or Config.DB_PATH

    def get_message_context(self, message_id):
        """
        Fetches full context for a given message_id including user preferences, 
        group/business context, and recent message history.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # 1. Fetch the core message details
        cursor.execute("SELECT * FROM messages WHERE message_id = ?", (message_id,))
        message_row = cursor.fetchone()
        if not message_row:
            # Fallback for evaluate.py which uses sample_messages
            cursor.execute("SELECT * FROM sample_messages WHERE message_id = ?", (message_id,))
            message_row = cursor.fetchone()
            if not message_row:
                return None
        
        msg = dict(message_row)
        user_id = msg['user_id']
        sender_id = msg['sender_user_id']
        group_id = msg['group_id']
        business_id = msg['business_id']

        # 2. Fetch User Profile Context
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user_row = cursor.fetchone()
        user_context = dict(user_row) if user_row else {}

        # 3. Fetch Group or Business Context
        group_context = {}
        business_context = {}
        if group_id and not pd.isna(group_id):
            cursor.execute("SELECT * FROM groups WHERE group_id = ?", (group_id,))
            group_row = cursor.fetchone()
            if group_row:
                group_context = dict(group_row)
            
            cursor.execute("SELECT group_muted_by_user, role, messages_sent_30d, messages_read_30d FROM group_members WHERE group_id = ? AND user_id = ?", (group_id, user_id))
            gm_row = cursor.fetchone()
            if gm_row:
                group_context.update(dict(gm_row))
                
        if business_id and not pd.isna(business_id):
            cursor.execute("SELECT * FROM business_accounts WHERE business_id = ?", (business_id,))
            bus_row = cursor.fetchone()
            if bus_row:
                business_context = dict(bus_row)
                
            cursor.execute("SELECT * FROM user_business_history WHERE business_id = ? AND user_id = ?", (business_id, user_id))
            ubh_row = cursor.fetchone()
            if ubh_row:
                business_context.update(dict(ubh_row))

        # 4. Fetch Recent Historical Messages & Events (Max 5)
        # To determine if there's repeated behavior or ongoing context
        history = []
        if group_id and not pd.isna(group_id):
            query = "SELECT message_id, message_text, created_at FROM message_history WHERE group_id = ? ORDER BY created_at DESC LIMIT 5"
            cursor.execute(query, (group_id,))
        elif business_id and not pd.isna(business_id):
            query = "SELECT message_id, message_text, created_at FROM message_history WHERE business_id = ? ORDER BY created_at DESC LIMIT 5"
            cursor.execute(query, (business_id,))
        elif sender_id and not pd.isna(sender_id):
            query = "SELECT message_id, message_text, created_at FROM message_history WHERE user_id = ? AND sender_user_id = ? ORDER BY created_at DESC LIMIT 5"
            cursor.execute(query, (user_id, sender_id))
        else:
            query = None

        if query:
            hist_rows = cursor.fetchall()
            for row in hist_rows:
                h_msg = dict(row)
                # Attach events for this historical message
                cursor.execute("SELECT message_opened, message_replied, message_reported, notification_dismissed, muted_after_message FROM message_events WHERE message_id = ? AND user_id = ?", (h_msg['message_id'], user_id))
                events = [dict(e) for e in cursor.fetchall()]
                h_msg['user_reactions'] = events
                history.append(h_msg)

        conn.close()

        # Build the final context block
        return {
            "current_message": msg,
            "target_user_profile": user_context,
            "group_context": group_context,
            "business_context": business_context,
            "recent_history": history
        }

if __name__ == "__main__":
    # Test script
    retriever = ContextRetriever("../whatsapp_data.db")
    print("Testing retriever for message_id: 1...")
    # Will need a valid message ID from the DB to test properly.
