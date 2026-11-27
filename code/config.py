import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """
    Centralized configuration for all tools in the Message Notification Router pipeline.
    Modify values here to change behavior across the entire system.
    """
    
    # ---------------------------------------------------------
    # 1. File Paths
    # ---------------------------------------------------------
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    
    DB_PATH = os.path.join(BASE_DIR, "whatsapp_data.db")
    MEDIA_DIR = os.path.join(BASE_DIR, "dataset", "media")
    MESSAGES_CSV_PATH = os.path.join(BASE_DIR, "dataset", "messages.csv")
    SAMPLE_CSV_PATH = os.path.join(BASE_DIR, "dataset", "sample_messages.csv")
    OUTPUT_CSV_PATH = os.path.join(BASE_DIR, "output.csv")
    PROMPT_PATH = os.path.join(BASE_DIR, "code", "prompts", "system_prompt.txt")

    # ---------------------------------------------------------
    # 2. Extractor Tool Configuration
    # ---------------------------------------------------------
    WHISPER_MODEL_SIZE = "tiny"  # Options: tiny, base, small, medium, large

    # ---------------------------------------------------------
    # 3. LLM Router Tool Configuration
    # ---------------------------------------------------------
    QWEN_BASE_URL = os.getenv("QWEN_BASE_URL", "http://localhost:11434/v1")
    QWEN_API_KEY = os.getenv("QWEN_API_KEY", "ollama")
    QWEN_MODEL_NAME = os.getenv("QWEN_MODEL_NAME", "qwen2.5-coder:latest")
    LLM_TEMPERATURE = 0.1
