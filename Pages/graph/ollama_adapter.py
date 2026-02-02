import requests
import json
from typing import Dict, Any, List

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "llama3.1"  # or llama3.1 for better function calling


def call_ollama(messages: List[Dict], tools: List[Dict] = None) -> Dict[str, Any]:
    """Call Ollama API with function calling support"""

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False
    }

    if tools:
        payload["tools"] = tools

    response = requests.post(OLLAMA_URL, json=payload)
    response.raise_for_status()

    return response.json()


def extract_tool_calls(response: Dict) -> tuple:
    """Extract text and tool calls from Ollama response"""
    message = response.get("message", {})
    content = message.get("content", "")
    tool_calls = message.get("tool_calls", [])

    # Convert to our format
    formatted_calls = []
    for i, tc in enumerate(tool_calls):
        formatted_calls.append({
            "name": tc.get("function", {}).get("name"),
            "args": tc.get("function", {}).get("arguments", {}),
            "id": f"call_{i}"
        })

    return content, formatted_calls


# Tool schema for Ollama
OLLAMA_TOOLS = [{
    "type": "function",
    "function": {
        "name": "complete_python_task",
        "description": "Executes Python code for data analysis and visualization",
        "parameters": {
            "type": "object",
            "properties": {
                "thought": {
                    "type": "string",
                    "description": "Your reasoning about what to do next"
                },
                "python_code": {
                    "type": "string",
                    "description": "Python code to execute"
                }
            },
            "required": ["thought", "python_code"]
        }
    }
}]
