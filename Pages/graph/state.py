from typing import List, Dict, Any
from Pages.data_models import InputData
from Pages.messages import BaseMessage


class AgentState:
    """Agent state to track conversation and data"""

    def __init__(self):
        self.messages: List[BaseMessage] = []
        self.input_data: List[InputData] = []
        self.intermediate_outputs: List[dict] = []
        self.current_variables: Dict[str, Any] = {}
        self.output_image_paths: List[str] = []

    def to_dict(self):
        return {
            "messages": self.messages,
            "input_data": self.input_data,
            "intermediate_outputs": self.intermediate_outputs,
            "current_variables": self.current_variables,
            "output_image_paths": self.output_image_paths
        }

    def update(self, updates: Dict[str, Any]):
        """Update state with new values"""
        for key, value in updates.items():
            if hasattr(self, key):
                current_value = getattr(self, key)
                if isinstance(current_value, list):
                    if isinstance(value, list):
                        current_value.extend(value)
                    else:
                        current_value.append(value)
                elif isinstance(current_value, dict):
                    current_value.update(value)
                else:
                    setattr(self, key, value)

