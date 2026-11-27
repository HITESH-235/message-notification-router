import os
import json
from openai import OpenAI
from config import Config

class LLMClient:
    def __init__(self):
        # We assume an OpenAI-compatible API for Qwen 2.5 (like Ollama or vLLM)
        self.client = OpenAI(base_url=Config.QWEN_BASE_URL, api_key=Config.QWEN_API_KEY)
        self.model_name = Config.QWEN_MODEL_NAME

        # Load system prompt
        with open(Config.PROMPT_PATH, "r") as f:
            self.system_prompt = f.read()

    def get_routing_decision(self, context_dict, extracted_media_text=""):
        """
        Sends the context to the Qwen 2.5 model and returns the parsed JSON decision.
        """
        # Inject extracted media text into the current message if present
        if extracted_media_text:
            context_dict["current_message"]["media_extracted_text"] = extracted_media_text
            
        user_prompt = f"Please route the following message based on context:\n\n{json.dumps(context_dict, indent=2)}"

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=Config.LLM_TEMPERATURE,
                response_format={ "type": "json_object" } # Attempt to enforce JSON if the model supports it
            )
            
            raw_output = response.choices[0].message.content.strip()
            
            # Basic cleanup in case the model returns markdown JSON blocks
            if raw_output.startswith("```json"):
                raw_output = raw_output[7:]
            if raw_output.endswith("```"):
                raw_output = raw_output[:-3]
                
            return json.loads(raw_output.strip())
            
        except Exception as e:
            print(f"Error querying LLM: {e}")
            # Fallback safe response if LLM fails or JSON is malformed
            return {
                "action": "digest",
                "message_type": "unknown",
                "reason": f"Fallback decision due to LLM error: {str(e)}",
                "confidence": 0.0,
                "evidence_message_ids": "none"
            }
