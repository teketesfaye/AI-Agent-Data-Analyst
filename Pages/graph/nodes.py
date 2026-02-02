import google.generativeai as genai
from google.generativeai.types import StopCandidateException
from google.api_core.exceptions import ResourceExhausted
from Pages.messages import AIMessage, ToolMessage, HumanMessage
from .state import AgentState
from .model_config import MODEL_CONFIGS, get_model_configs
import json
import time
from typing import Literal, Dict, Any, Optional
from .tools import TOOLS, GEMINI_TOOL
import os

# Configure tool to be used automatically
try:
    tool_config = genai.protos.ToolConfig(
        function_calling_config=genai.protos.FunctionCallingConfig(
            mode=genai.protos.FunctionCallingConfig.Mode.ANY
        )
    )
except Exception:
    tool_config = None

# Track which model config is currently active
current_model_index = 0


def get_model():
    """Get the current Gemini model with fallback support"""
    global current_model_index

    # Refresh configs in case API key was added at runtime
    configs = get_model_configs()

    if not configs:
        raise ValueError("No Gemini API key configured. Please set GOOGLE_API_KEY in the sidebar.")

    if current_model_index >= len(configs):
        current_model_index = 0

    config = configs[current_model_index]

    # Configure API key for this model
    genai.configure(api_key=config["api_key"])

    return genai.GenerativeModel(
        model_name=config["model_name"],
        tools=[GEMINI_TOOL],
        tool_config=tool_config
    ), config


def send_message_with_retry(chat, message_parts, max_retries=None):
    """Send message with automatic fallback to different API keys on rate limit"""
    global current_model_index

    configs = get_model_configs()
    if max_retries is None:
        max_retries = max(len(configs), 1)

    last_error = None
    current_chat = chat

    for attempt in range(max_retries):
        try:
            # Try to send message
            response = current_chat.send_message(message_parts)
            return response

        except ResourceExhausted as e:
            last_error = e
            error_str = str(e)

            # Check if it's a daily quota exhaustion (more serious than per-minute)
            if "PerDay" in error_str:
                print(f"❌ Daily quota exhausted for {configs[current_model_index]['description']}")
                # Try next API key immediately
                current_model_index = (current_model_index + 1) % len(configs)

                if attempt < max_retries - 1:
                    new_model, new_config = get_model()
                    print(f"🔄 Switching to {new_config['description']}...")
                    current_chat = new_model.start_chat(history=list(current_chat.history))
                else:
                    raise Exception(f"All API keys exhausted their daily quota. Please wait 24 hours or add more API keys via GOOGLE_API_KEY_2, GOOGLE_API_KEY_3 env variables.")
            else:
                # Per-minute rate limit - extract retry delay and wait
                import re
                retry_match = re.search(r'retry in ([\d.]+)s', error_str)
                if retry_match and attempt < max_retries - 1:
                    retry_seconds = float(retry_match.group(1))
                    print(f"⏳ Rate limit hit. Waiting {retry_seconds:.1f}s...")
                    time.sleep(retry_seconds + 1)
                    # Don't switch model, just retry
                    continue
                else:
                    # Try next model
                    current_model_index = (current_model_index + 1) % len(configs)
                    if attempt < max_retries - 1:
                        new_model, new_config = get_model()
                        print(f"🔄 Switching to {new_config['description']}...")
                        current_chat = new_model.start_chat(history=list(current_chat.history))
                    else:
                        raise Exception(f"All API keys exhausted. Add more via GOOGLE_API_KEY_2 env variable.")

        except StopCandidateException as e:
            # Model tried invalid function, re-raise to handle in call_model
            raise

        except Exception as e:
            # For other errors, just raise
            raise

    raise last_error

# Load prompt
with open(os.path.join(os.path.dirname(__file__), "../prompts/main_prompt.md"), "r") as file:
    SYSTEM_PROMPT = file.read()


def create_data_summary(state: AgentState) -> str:
    """Create summary of available data"""
    summary = ""
    variables = []
    for d in state.input_data:
        variables.append(d.variable_name)
        summary += f"\n\nVariable: {d.variable_name}\n"
        summary += f"Description: {d.data_description}"

    if state.current_variables:
        remaining_variables = [v for v in state.current_variables if v not in variables]
        for v in remaining_variables:
            summary += f"\n\nVariable: {v}"
    return summary


def route_to_tools(state: AgentState) -> Literal["tools", "__end__"]:
    """
    Route to tools if the last message has tool calls, otherwise end.
    """
    if state.messages:
        ai_message = state.messages[-1]
        if isinstance(ai_message, AIMessage) and ai_message.tool_calls:
            return "tools"
    return "__end__"


def convert_messages_to_gemini_format(messages: list) -> list:
    """Convert our message format to Gemini's format"""
    gemini_messages = []

    for msg in messages:
        if isinstance(msg, HumanMessage):
            gemini_messages.append({
                "role": "user",
                "parts": [msg.content]
            })
        elif isinstance(msg, AIMessage):
            if msg.tool_calls:
                # Message with function call
                parts = []
                if msg.content:
                    parts.append(msg.content)
                gemini_messages.append({
                    "role": "model",
                    "parts": parts
                })
            else:
                # Regular text message
                gemini_messages.append({
                    "role": "model",
                    "parts": [msg.content]
                })
        elif isinstance(msg, ToolMessage):
            # Tool response
            gemini_messages.append({
                "role": "function",
                "parts": [{
                    "function_response": {
                        "name": msg.name,
                        "response": {"result": msg.content}
                    }
                }]
            })

    return gemini_messages


def call_model(state: AgentState) -> Dict[str, Any]:
    """Call Gemini model with current state"""
    # Prepare data summary
    current_data_template = """The following data is available:\n{data_summary}"""
    data_summary_content = current_data_template.format(data_summary=create_data_summary(state))

    # Get current model with fallback support
    model, config = get_model()

    # Start chat with system instruction
    chat = model.start_chat(history=[])

    # Build conversation history with system prompt at the beginning
    gemini_messages = []

    # Add system prompt as first user message
    gemini_messages.append({
        "role": "user",
        "parts": [SYSTEM_PROMPT + "\n\n" + data_summary_content]
    })

    # If there are existing messages, convert them
    if len(state.messages) > 0:
        # Add acknowledgment from model
        gemini_messages.append({
            "role": "model",
            "parts": ["I understand. I'm ready to help with data analysis."]
        })

        # Add conversation history
        for msg in state.messages:
            if isinstance(msg, HumanMessage):
                gemini_messages.append({
                    "role": "user",
                    "parts": [msg.content]
                })
            elif isinstance(msg, AIMessage):
                parts = [msg.content] if msg.content else ["I'll help with that."]
                gemini_messages.append({
                    "role": "model",
                    "parts": parts
                })

    # Send message to model
    response = None
    try:
        if len(gemini_messages) > 2:  # If there's conversation history
            # Build history excluding the last user message
            for msg in gemini_messages[:-1]:
                chat.history.append(msg)

            # Send the last message with retry/fallback
            last_msg = gemini_messages[-1]
            response = send_message_with_retry(chat, last_msg["parts"])
        else:
            # First message with system prompt
            response = send_message_with_retry(chat, gemini_messages[-1]["parts"])
    except StopCandidateException as e:
        # Model tried to call an invalid function - extract partial response
        # The exception contains the response up to the point of error
        response = e.candidate if hasattr(e, 'candidate') else None
        if response is None:
            # Fallback: create error message
            ai_message = AIMessage(
                content="I apologize for the confusion. I can only use the 'complete_python_task' function to execute Python code. Let me try again.",
                tool_calls=[]
            )
            return {
                "messages": [ai_message],
                "intermediate_outputs": [data_summary_content]
            }

    # Extract tool calls if any
    tool_calls = []
    response_text = ""

    if response and hasattr(response, 'candidates') and len(response.candidates) > 0:
        candidate = response.candidates[0]
        if hasattr(candidate.content, 'parts'):
            for part in candidate.content.parts:
                if hasattr(part, 'text') and part.text:
                    response_text = part.text
                elif hasattr(part, 'function_call'):
                    fc = part.function_call
                    # Only accept valid tool calls
                    if fc.name in TOOLS:
                        tool_calls.append({
                            "name": fc.name,
                            "args": dict(fc.args),
                            "id": f"call_{len(tool_calls)}"
                        })
                    else:
                        # Invalid function call, skip it and add error message
                        response_text += f"\n\n[Error: Attempted to call undefined function '{fc.name}'. Only 'complete_python_task' is available. Please try again.]"
    elif response and hasattr(response, 'content') and hasattr(response.content, 'parts'):
        # Handle case where response is the candidate directly (from exception)
        for part in response.content.parts:
            if hasattr(part, 'text') and part.text:
                response_text = part.text
            elif hasattr(part, 'function_call'):
                fc = part.function_call
                # Only accept valid tool calls
                if fc.name in TOOLS:
                    tool_calls.append({
                        "name": fc.name,
                        "args": dict(fc.args),
                        "id": f"call_{len(tool_calls)}"
                    })
                else:
                    response_text += f"\n\n[Error: Function '{fc.name}' is not available. Only 'complete_python_task' can be used.]"

    # Create AI message
    ai_message = AIMessage(
        content=response_text if response_text else "Executing function...",
        tool_calls=tool_calls
    )

    return {
        "messages": [ai_message],
        "intermediate_outputs": [data_summary_content]
    }


def call_tools(state: AgentState) -> Dict[str, Any]:
    """Execute tool calls"""
    last_message = state.messages[-1]
    tool_messages = []
    state_updates = {}

    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        for tool_call in last_message.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]

            # Get the tool function
            if tool_name in TOOLS:
                tool_func = TOOLS[tool_name]

                # Execute tool with state
                try:
                    message, updates = tool_func(
                        graph_state=state.to_dict(),
                        **tool_args
                    )

                    tool_messages.append(ToolMessage(
                        content=str(message),
                        name=tool_name,
                        tool_call_id=tool_call["id"]
                    ))

                    state_updates.update(updates)
                except Exception as e:
                    tool_messages.append(ToolMessage(
                        content=f"Error: {str(e)}",
                        name=tool_name,
                        tool_call_id=tool_call["id"]
                    ))
            else:
                # Handle undefined tools
                error_msg = f"Error: Tool '{tool_name}' is not available. You can only use the 'complete_python_task' tool. Please call 'complete_python_task' with your Python code instead."
                tool_messages.append(ToolMessage(
                    content=error_msg,
                    name=tool_name,
                    tool_call_id=tool_call["id"]
                ))

    if "messages" not in state_updates:
        state_updates["messages"] = []

    state_updates["messages"] = tool_messages
    return state_updates
