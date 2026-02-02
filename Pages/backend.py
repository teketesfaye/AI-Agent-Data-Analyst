from Pages.messages import HumanMessage, AIMessage
from typing import List
from Pages.graph.state import AgentState
from Pages.data_models import InputData
import os

# Choose model backend: 'gemini' or 'ollama'
MODEL_BACKEND = os.getenv("MODEL_BACKEND", "gemini")

if MODEL_BACKEND == "ollama":
    from Pages.graph.nodes_ollama import call_model, call_tools, route_to_tools
else:
    from Pages.graph.nodes import call_model, call_tools, route_to_tools


class PythonChatbot:
    def __init__(self):
        super().__init__()
        self.state = AgentState()
        self.output_image_paths = {}

    def create_graph(self):
        """Graph creation is now handled internally in user_sent_message"""
        pass

    def user_sent_message(self, user_query, input_data: List[InputData]):
        """Process user message through agent workflow"""
        # Track starting images
        starting_image_paths_set = set(sum(self.output_image_paths.values(), []))

        # Update state with new data
        self.state.input_data = input_data

        # Add user message
        user_message = HumanMessage(content=user_query)
        self.state.messages.append(user_message)

        # Run agent loop with recursion limit
        max_iterations = 5
        iteration = 0

        try:
            while iteration < max_iterations:
                iteration += 1

                # Call model
                model_output = call_model(self.state)
                self.state.update(model_output)

                # Check if we should route to tools or end
                next_step = route_to_tools(self.state)

                if next_step == "__end__":
                    break

                # Call tools if needed
                if next_step == "tools":
                    tool_output = call_tools(self.state)
                    self.state.update(tool_output)

        except Exception as e:
            error_msg = AIMessage(content=f"Error during processing: {str(e)}", tool_calls=[])
            self.state.messages.append(error_msg)

        # Track new images
        new_image_paths = set(self.state.output_image_paths) - starting_image_paths_set
        self.output_image_paths[len(self.state.messages) - 1] = list(new_image_paths)

    def reset_chat(self):
        """Reset chat history"""
        self.state = AgentState()
        self.output_image_paths = {}

    @property
    def chat_history(self):
        """Get chat history"""
        return self.state.messages

    @property
    def intermediate_outputs(self):
        """Get intermediate outputs"""
        return self.state.intermediate_outputs
