import sys
from io import StringIO
import os
from typing import Tuple, Dict, Any
import plotly.graph_objects as go
import plotly.io as pio
import plotly.express as px
import pandas as pd
import sklearn

persistent_vars = {}


def load_any_dataset(file_path: str, table_name: str) -> str:
    """
    Load ANY format and convert to CSV for agent analysis.
    Supports: xlsx, xls, csv, json, parquet, feather

    Args:
        file_path: Path to the input file
        table_name: Name for the output table (used as CSV filename)

    Returns:
        Success message with row count and file path
    """
    # Auto-detect format & load
    if file_path.endswith(('.xlsx', '.xls')):
        try:
            df = pd.read_excel(file_path)
        except ImportError:
            raise ImportError("openpyxl is required for Excel files. Install with: pip install openpyxl")
    elif file_path.endswith('.csv'):
        try:
            df = pd.read_csv(file_path, encoding='utf-8')
        except UnicodeDecodeError:
            # Fallback to a common alternative encoding if UTF-8 fails
            df = pd.read_csv(file_path, encoding='latin-1')
    elif file_path.endswith('.json'):
        df = pd.read_json(file_path)
    elif file_path.endswith('.parquet'):
        try:
            df = pd.read_parquet(file_path)
        except ImportError:
            raise ImportError("pyarrow or fastparquet is required for Parquet files. Install with: pip install pyarrow")
    elif file_path.endswith('.feather'):
        try:
            df = pd.read_feather(file_path)
        except ImportError:
            raise ImportError("pyarrow is required for Feather files. Install with: pip install pyarrow")
    else:
        raise ValueError(f"Unsupported file format: {file_path}. Supported: csv, xlsx, xls, json, parquet, feather")

    # Ensure uploads directory exists
    if not os.path.exists("uploads"):
        os.makedirs("uploads")

    # Save as CSV for consistent agent access
    new_file_path = f"uploads/{table_name}.csv"
    df.to_csv(new_file_path, index=False, encoding='utf-8')

    return f"Loaded {len(df)} rows to {new_file_path}"


plotly_saving_code = """import pickle
import uuid
import plotly

for figure in plotly_figures:
    pickle_filename = f"images/plotly_figures/pickle/{uuid.uuid4()}.pickle"
    with open(pickle_filename, 'wb') as f:
        pickle.dump(figure, f)
"""


# Define tool schema for Gemini
# Using Gemini's proper function declaration format
# import google.generativeai as genai

# COMPLETE_PYTHON_TASK_DECLARATION = genai.protos.FunctionDeclaration(
#     name="complete_python_task",
#     description="Completes a python task by executing Python code to perform analyses, create datasets, or create visualizations",
#     parameters=genai.protos.Schema(
#         type=genai.protos.Type.OBJECT,
#         properties={
#             "thought": genai.protos.Schema(
#                 type=genai.protos.Type.STRING,
#                 description="Internal thought about the next action to be taken, and the reasoning behind it. This should be formatted in MARKDOWN and be high quality."
#             ),
#             "python_code": genai.protos.Schema(
#                 type=genai.protos.Type.STRING,
#                 description="Python code to be executed to perform analyses, create a new dataset or create a visualization."
#             )
#         },
#         required=["thought", "python_code"]
#     )
# )


def complete_python_task(graph_state: Dict[str, Any], thought: str, python_code: str) -> Tuple[str, dict]:
    """Completes a python task

    Args:
        graph_state: The current agent state
        thought: Internal thought about the next action to be taken
        python_code: Python code to be executed
    """
    current_variables = graph_state.get("current_variables", {})
    for input_dataset in graph_state.get("input_data", []):
        if input_dataset.variable_name not in current_variables:
            current_variables[input_dataset.variable_name] = pd.read_csv(input_dataset.data_path)

    if not os.path.exists("images/plotly_figures/pickle"):
        os.makedirs("images/plotly_figures/pickle")

    current_image_pickle_files = os.listdir("images/plotly_figures/pickle")
    try:
        # Capture stdout
        old_stdout = sys.stdout
        sys.stdout = StringIO()

        # Execute the code and capture the result
        exec_globals = globals().copy()
        exec_globals.update(persistent_vars)
        exec_globals.update(current_variables)
        exec_globals.update({"plotly_figures": []})

        exec(python_code, exec_globals)
        persistent_vars.update({k: v for k, v in exec_globals.items() if k not in globals()})

        # Get the captured stdout
        output = sys.stdout.getvalue()

        # Restore stdout
        sys.stdout = old_stdout

        updated_state = {
            "intermediate_outputs": [{"thought": thought, "code": python_code, "output": output}],
            "current_variables": persistent_vars
        }

        figures_list = exec_globals.get('plotly_figures', [])
        if figures_list:
            exec(plotly_saving_code, exec_globals)
            new_image_folder_contents = os.listdir("images/plotly_figures/pickle")
            new_image_files = [file for file in new_image_folder_contents if file not in current_image_pickle_files]
            if new_image_files:
                updated_state["output_image_paths"] = new_image_files
                output += f"\n[Created {len(new_image_files)} visualization(s)]"

        persistent_vars["plotly_figures"] = []

        return output, updated_state
    except Exception as e:
        return str(e), {"intermediate_outputs": [{"thought": thought, "code": python_code, "output": str(e)}]}


# Tool registry
TOOLS = {
    "complete_python_task": complete_python_task,
    "load_any_dataset": load_any_dataset,
}

# Create tool for Gemini - using dictionary format for compatibility
GEMINI_TOOL = {
    "function_declarations": [{
        "name": "complete_python_task",
        "description": "Executes Python code for data analysis and visualization. Use this tool to analyze data, create charts, and perform calculations.",
        "parameters": {
            "type": "object",
            "properties": {
                "thought": {
                    "type": "string",
                    "description": "Your reasoning about what analysis or visualization to perform"
                },
                "python_code": {
                    "type": "string",
                    "description": "Python code to execute. You have access to pandas (pd), plotly.express (px), plotly.graph_objects (go), and the loaded dataframes. To create visualizations, append figures to the 'plotly_figures' list."
                }
            },
            "required": ["thought", "python_code"]
        }
    }]
}