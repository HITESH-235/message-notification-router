import pandas as pd
import os
from tqdm import tqdm
from retriever import ContextRetriever
from extractors import MultimodalExtractor
from llm_client import LLMClient
from config import Config

def evaluate():
    print("Initializing Message Notification Router Evaluator...")
    
    # 1. Initialize Components
    retriever = ContextRetriever(db_path=Config.DB_PATH)
    extractor = MultimodalExtractor(media_dir=Config.MEDIA_DIR)
    llm_client = LLMClient()
    
    # 2. Load the sample messages (which contain ground truth)
    sample_path = Config.SAMPLE_CSV_PATH
    
    try:
        df_sample = pd.read_csv(sample_path)
    except FileNotFoundError:
        print(f"Error: {sample_path} not found.")
        return
        
    print(f"Loaded {len(df_sample)} sample messages for evaluation.")
    
    correct_actions = 0
    correct_types = 0
    total = 0

    # 3. Process each message and compare
    for index, row in tqdm(df_sample.iterrows(), total=len(df_sample), desc="Evaluating accuracy"):
        message_id = row['message_id']
        media_type = row.get('media_type', '')
        media_id = row.get('media_id', '')
        
        # Ground truth
        expected_action = str(row.get('action', '')).strip().lower()
        expected_type = str(row.get('message_type', '')).strip().lower()
        
        # Step A: Extract media text (if any)
        extracted_text = ""
        if media_type in ['image', 'voice']:
            extracted_text = extractor.extract_text_from_media(media_type, media_id)
            
        # Step B: Retrieve Context
        context = retriever.get_message_context(message_id)
        if not context:
            print(f"\nWarning: No context found in DB for sample message {message_id}")
            continue
            
        # Step C: Ask LLM for Routing Decision
        decision = llm_client.get_routing_decision(context, extracted_media_text=extracted_text)
        
        predicted_action = str(decision.get("action", "")).strip().lower()
        predicted_type = str(decision.get("message_type", "")).strip().lower()
        
        total += 1
        if predicted_action == expected_action:
            correct_actions += 1
        else:
            print(f"\n[MISMATCH - ACTION] Msg: {message_id} | Expected: {expected_action} | Predicted: {predicted_action}")
            print(f"Reasoning given: {decision.get('reason')}")
            
        if predicted_type == expected_type:
            correct_types += 1

    # 4. Final Scores
    if total > 0:
        action_accuracy = (correct_actions / total) * 100
        type_accuracy = (correct_types / total) * 100
        
        print("\n" + "="*40)
        print("EVALUATION RESULTS")
        print("="*40)
        print(f"Total Messages Evaluated: {total}")
        print(f"Action Accuracy:       {action_accuracy:.2f}% ({correct_actions}/{total})")
        print(f"Message Type Accuracy: {type_accuracy:.2f}% ({correct_types}/{total})")
        print("="*40)
    else:
        print("No messages were evaluated successfully.")

if __name__ == "__main__":
    evaluate()
