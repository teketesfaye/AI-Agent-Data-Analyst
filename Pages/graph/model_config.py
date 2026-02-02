import os
from typing import List, Dict, Any

# Configure multiple API keys and models here
# The system will try them in order if one hits rate limits

def get_model_configs() -> List[Dict[str, Any]]:
    """Get available model configurations based on set API keys"""
    configs = [
        {
            "api_key": os.getenv("GOOGLE_API_KEY", ""),
            "model_name": "gemini-2.0-flash-exp",
            "description": "Gemini 2.0 Flash"
        },
        {
            "api_key": os.getenv("GOOGLE_API_KEY_2", ""),
            "model_name": "gemini-exp-1206",
            "description": "Gemini 2.5 Pro"
        }
    ]

    # Filter out configs with empty or placeholder keys
    valid_configs = [
        config for config in configs
        if config["api_key"] and len(config["api_key"]) > 10 and not config["api_key"].startswith("YOUR_")
    ]

    return valid_configs


# Get available configurations
MODEL_CONFIGS = get_model_configs()

# Don't raise error here - let the backend handle missing configs gracefully
