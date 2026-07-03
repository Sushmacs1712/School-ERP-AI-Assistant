import json
import os
from typing import Any, Dict, List

# Get project root directory
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MOCK_DATA_DIR = os.path.join(PROJECT_ROOT, "mock_data")

def load_json_file(filename: str) -> List[Dict[str, Any]]:
    """Loads a mock JSON file from the mock_data directory."""
    filepath = os.path.join(MOCK_DATA_DIR, filename)
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Mock data file {filename} not found at {filepath}")
    
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Error parsing JSON from file {filename}: {str(e)}")
