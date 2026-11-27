import pandas as pd
import os
import csv
from tqdm import tqdm
from retriever import ContextRetriever
from extractors import MultimodalExtractor
from llm_client import LLMClient
from config import Config

def main():
    print("Initializing Message Notification Router Pipeline...")
    
    # 1. Initialize Components
    retriever = ContextRetriever(db_path=Config.DB_PATH)
    extractor = MultimodalExtractor(media_dir=Config.MEDIA_DIR)
    llm_client = LLMClient()
    
    # 2. Load the target messages
    messages_path = Config.MESSAGES_CSV_PATH
    output_path = Config.OUTPUT_CSV_PATH
    
    try:
        df_messages = pd.read_csv(messages_path)
    except FileNotFoundError:
        print(f"Error: {messages_path} not found.")
        return
        
    print(f"Loaded {len(df_messages)} messages to process.")
    
    # Ensure output.csv exists with correct headers
    headers = ["message_id", "action", "message_type", "reason", "confidence", "evidence_message_ids"]
    with open(output_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)

    # 3. Process each message
    for index, row in tqdm(df_messages.iterrows(), total=len(df_messages), desc="Processing messages"):
        message_id = row['message_id']
        media_type = row.get('media_type', '')
        media_id = row.get('media_id', '')
        
        # Step A: Extract media text (if any)
        extracted_text = ""
        if media_type in ['image', 'voice']:
            extracted_text = extractor.extract_text_from_media(media_type, media_id)
            
        # Step B: Retrieve Context
        context = retriever.get_message_context(message_id)
        if not context:
            print(f"Warning: No context found in DB for message {message_id}")
            continue
            
        # Step C: Ask LLM for Routing Decision
        decision = llm_client.get_routing_decision(context, extracted_media_text=extracted_text)
        
        # Extract fields safely
        action = decision.get("action", "digest")
        msg_type = decision.get("message_type", "unknown")
        reason = decision.get("reason", "No reason provided")
        confidence = decision.get("confidence", 0.0)
        evidence = decision.get("evidence_message_ids", "none")
        
        # Step D: Write to output.csv immediately (to avoid data loss on crash)
        with open(output_path, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([message_id, action, msg_type, reason, confidence, evidence])
            
    print(f"\nProcessing complete! Results saved to {output_path}")

if __name__ == "__main__":
    main()
