from dataclasses import dataclass
from typing import List, Dict, Any, Optional


@dataclass
class BaseMessage:
    """Base message class"""
    content: str

    def __str__(self):
        return self.content


@dataclass
class HumanMessage(BaseMessage):
    """Message from human user"""
    role: str = "user"


@dataclass
class AIMessage(BaseMessage):
    """Message from AI assistant"""
    role: str = "model"
    tool_calls: Optional[List[Dict[str, Any]]] = None

    def __post_init__(self):
        if self.tool_calls is None:
            self.tool_calls = []


@dataclass
class ToolMessage(BaseMessage):
    """Message from tool execution"""
    role: str = "function"
    name: str = ""
    tool_call_id: str = ""
