from Pages.messages import AIMessage, ToolMessage, HumanMessage
from .state import AgentState
from typing import Literal, Dict, Any
from .tools import TOOLS
from .ollama_adapter import call_ollama, extract_tool_calls, OLLAMA_TOOLS
import os

# Load prompt
with open(os.path.join(os.path.dirname(__file__), "../prompts/main_prompt.md"), "r") as file:
    SYSTEM_PROMPT = file.read()


def create_data_summary(state: AgentState) -> str:
    """Create summary of available data"""
    summary = ""
    for d in state.input_data:
        summary += f"\n\nVariable: {d.variable_name}\n"
        summary += f"Description: {d.data_description}"

    if state.current_variables:
        remaining = [v for v in state.current_variables if v not in [d.variable_name for d in state.input_data]]
        for v in remaining:
            summary += f"\n\nVariable: {v}"
    return summary


def route_to_tools(state: AgentState) -> Literal["tools", "__end__"]:
    """Route to tools if last message has tool calls"""
    if state.messages:
        ai_message = state.messages[-1]
        if isinstance(ai_message, AIMessage) and ai_message.tool_calls:
            return "tools"
    return "__end__"


def call_model(state: AgentState) -> Dict[str, Any]:
    """Call Ollama model with current state"""

    # Prepare data summary
    data_summary = create_data_summary(state)

    # Build messages for Ollama
    ollama_messages = []

    # System message
    ollama_messages.append({
        "role": "system",
        "content": SYSTEM_PROMPT + f"\n\nThe following data is available:\n{data_summary}"
    })

    # Add conversation history
    for msg in state.messages:
        if isinstance(msg, HumanMessage):
            ollama_messages.append({
                "role": "user",
                "content": msg.content
            })
        elif isinstance(msg, AIMessage):
            ollama_messages.append({
                "role": "assistant",
                "content": msg.content if msg.content else "I'll execute the code."
            })
        elif isinstance(msg, ToolMessage):
            # Send tool result and instruct to respond without more tool calls
            ollama_messages.append({
                "role": "user",
                "content": f"[Tool Output]:\n{msg.content}\n\nBased on this output, provide a clear response to the user. Do NOT call any more tools."
            })

    # Check if we already have tool results (don't offer tools again)
    has_tool_results = any(isinstance(m, ToolMessage) for m in state.messages)

    # Call Ollama
    try:
        response = call_ollama(ollama_messages, tools=None if has_tool_results else OLLAMA_TOOLS)
        response_text, tool_calls = extract_tool_calls(response)

        # Force no more tool calls after first execution
        if has_tool_results:
            tool_calls = []

        ai_message = AIMessage(
            content=response_text if response_text else ("Analysis complete." if has_tool_results else "Executing function..."),
            tool_calls=tool_calls
        )

        return {
            "messages": [ai_message],
            "intermediate_outputs": [data_summary]
        }

    except Exception as e:
        # Fallback on error
        ai_message = AIMessage(
            content=f"Error calling Ollama: {str(e)}. Make sure Ollama is running: `ollama serve`",
            tool_calls=[]
        )
        return {
            "messages": [ai_message],
            "intermediate_outputs": [data_summary]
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

            if tool_name in TOOLS:
                tool_func = TOOLS[tool_name]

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
                error_msg = f"Error: Tool '{tool_name}' not available. Only 'complete_python_task' can be used."
                tool_messages.append(ToolMessage(
                    content=error_msg,
                    name=tool_name,
                    tool_call_id=tool_call["id"]
                ))

    if "messages" not in state_updates:
        state_updates["messages"] = []

    state_updates["messages"] = tool_messages
    return state_updates
