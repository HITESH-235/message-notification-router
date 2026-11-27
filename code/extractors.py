import os
# pyrefly: ignore [missing-import]
import whisper
# pyrefly: ignore [missing-import]
import pytesseract
from PIL import Image
from config import Config

class MultimodalExtractor:
    def __init__(self, media_dir=None):
        self.media_dir = media_dir or Config.MEDIA_DIR
        # Load the whisper model for speed
        # This will download the model weights on the first run (~150MB)
        try:
            self.whisper_model = whisper.load_model(Config.WHISPER_MODEL_SIZE)
        except Exception as e:
            print(f"Warning: Whisper failed to load. Audio extraction will fail. {e}")
            self.whisper_model = None

    def extract_text_from_media(self, media_type, media_id):
        """
        Extracts text from the given media file based on its type.
        media_type must be either 'image' or 'voice'.
        Returns the extracted text string or an empty string if failed.
        """
        if not media_id or pd.isna(media_id):
            return ""

        if media_type == 'image':
            return self._extract_image(media_id)
        elif media_type == 'voice':
            return self._extract_audio(media_id)
        return ""

    def _extract_image(self, media_id):
        try:
            # We assume image file extension is .jpg or .png
            # To be safe, we check both
            img_path_jpg = os.path.join(self.media_dir, "images", f"{media_id}.jpg")
            img_path_png = os.path.join(self.media_dir, "images", f"{media_id}.png")
            
            img_path = img_path_jpg if os.path.exists(img_path_jpg) else img_path_png
            
            if not os.path.exists(img_path):
                print(f"Warning: Image file not found for {media_id}")
                return ""

            img = Image.open(img_path)
            # Use Tesseract OCR
            text = pytesseract.image_to_string(img)
            return text.strip()
        except Exception as e:
            print(f"Error during OCR extraction for {media_id}: {e}")
            return ""

    def _extract_audio(self, media_id):
        if not self.whisper_model:
            return ""
            
        try:
            # Assume audio is .ogg or .mp3
            audio_path_ogg = os.path.join(self.media_dir, "audio", f"{media_id}.ogg")
            audio_path_mp3 = os.path.join(self.media_dir, "audio", f"{media_id}.mp3")
            
            audio_path = audio_path_ogg if os.path.exists(audio_path_ogg) else audio_path_mp3
            
            if not os.path.exists(audio_path):
                print(f"Warning: Audio file not found for {media_id}")
                return ""

            # Transcribe with Whisper
            result = self.whisper_model.transcribe(audio_path)
            return result["text"].strip()
        except Exception as e:
            print(f"Error during audio transcription for {media_id}: {e}")
            return ""

import pandas as pd # required for pd.isna check above