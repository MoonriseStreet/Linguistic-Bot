"""Load and expose book hierarchy from book_hierarchy.json.

To edit: change book_hierarchy.json. Top-level keys = testament (display).
Inner keys = group (use [A-Za-z0-9_], they go in callback_data). Values = book names as in DB.
"""

import json
from pathlib import Path
from typing import List, Tuple

_PATH = Path(__file__).resolve().parent / "book_hierarchy.json"

# Map: testament display name (JSON top key) -> short id for callback_data
_DISPLAY_TO_ID = {"Old Testament": "OT", "New Testament": "NT", "Deuterocanonical": "DC"}
_ID_TO_DISPLAY = {v: k for k, v in _DISPLAY_TO_ID.items()}


def _load() -> dict:
    with open(_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return {k: v for k, v in data.items() if not k.startswith("_")}


def get_testaments() -> List[Tuple[str, str]]:
    """Returns [(id, display_name), ...] e.g. [('OT','Old Testament'), ...]."""
    raw = _load()
    return [(_DISPLAY_TO_ID[k], k) for k in raw if k in _DISPLAY_TO_ID]


def get_groups(testament_id: str) -> List[Tuple[str, str]]:
    """Returns [(group_key, group_key), ...]. Use group_key as display; or edit to add labels."""
    raw = _load()
    disp = _ID_TO_DISPLAY.get(testament_id)
    if not disp or disp not in raw:
        return []
    groups = raw[disp]
    if not isinstance(groups, dict):
        return []
    return [(k, k) for k in groups]


def get_books_in_group(testament_id: str, group_key: str) -> List[str]:
    """Returns list of book names for the given testament and group."""
    raw = _load()
    disp = _ID_TO_DISPLAY.get(testament_id)
    if not disp or disp not in raw:
        return []
    groups = raw[disp]
    if not isinstance(groups, dict):
        return []
    return list(groups.get(group_key, []))
