"""
task_modifier.py — Dynamic task modification system for autoresearch agent.

Provides functions to add, remove, and update research tasks in tasks.py.
All modifications maintain Python syntax validity and create backups before writing.

Functions:
  - add_task(category, prompt, difficulty, success_criteria, max_time_seconds)
  - remove_task(task_id)
  - update_success_criteria(task_id, new_criteria)
  - modify_tasks_file(changes)
"""

import re
import shutil
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime


# Path to tasks.py
TASKS_FILE = Path(__file__).parent / "tasks.py"


def _get_next_task_id(category: str) -> str:
    """
    Generate the next task_id for a given category (e.g., 'coding-036').
    Reads tasks.py and finds the highest existing number for the category.
    """
    if not TASKS_FILE.exists():
        raise FileNotFoundError(f"tasks.py not found at {TASKS_FILE}")

    content = TASKS_FILE.read_text()

    # Find all task_id values matching pattern category-NNN
    pattern = rf'task_id="{category}-(\d+)"'
    matches = re.findall(pattern, content)

    if not matches:
        next_num = 1
    else:
        next_num = max(int(m) for m in matches) + 1

    return f"{category}-{next_num:03d}"


def _backup_tasks_file() -> Path:
    """
    Create a timestamped backup of tasks.py.
    Returns the path to the backup file.
    """
    if not TASKS_FILE.exists():
        raise FileNotFoundError(f"tasks.py not found at {TASKS_FILE}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = TASKS_FILE.parent / f"tasks_backup_{timestamp}.py"
    shutil.copy2(TASKS_FILE, backup_path)
    return backup_path


def _validate_python_syntax(content: str) -> bool:
    """
    Attempt to compile the content to verify it's valid Python.
    Returns True if valid, False otherwise.
    """
    try:
        compile(content, "<string>", "exec")
        return True
    except SyntaxError:
        return False


def _format_task_definition(
    task_id: str,
    category: str,
    prompt: str,
    success_criteria: List[str],
    difficulty: int,
    max_time_seconds: int = 300,
) -> str:
    """
    Format a ResearchTask definition as Python code.
    Returns a string that can be inserted into the task pool.
    """
    # Escape quotes in prompt and criteria
    prompt_safe = prompt.replace('"""', r'\"\"\"').replace('"', '\\"')
    criteria_strs = [f'            "{c.replace('"', '\\"')}"' for c in success_criteria]
    criteria_str = ",\n".join(criteria_strs)

    task_def = (
        f'    ResearchTask(\n'
        f'        task_id="{task_id}",\n'
        f'        category=CATEGORY_{category.upper()},\n'
        f'        prompt=(\n'
        f'            "{prompt_safe}"\n'
        f'        ),\n'
        f'        success_criteria=[\n'
        f'{criteria_str}\n'
        f'        ],\n'
        f'        difficulty={difficulty},\n'
        f'        max_time_seconds={max_time_seconds},\n'
        f'    ),\n'
    )
    return task_def


def add_task(
    category: str,
    prompt: str,
    difficulty: int,
    success_criteria: Optional[List[str]] = None,
    max_time_seconds: int = 300,
) -> bool:
    """
    Add a new task to tasks.py.

    Args:
        category: Task category (e.g., 'coding', 'analysis', 'design')
        prompt: Task prompt/description
        difficulty: Difficulty level (1-10)
        success_criteria: List of success criteria (optional, defaults to empty list)
        max_time_seconds: Max time budget in seconds (default 300)

    Returns:
        True if successful, False otherwise.

    Side effects:
        - Creates a backup of tasks.py
        - Modifies tasks.py to append the new task
        - If validation fails, does NOT write (file remains unchanged)
    """
    # Validate inputs
    if category not in [
        "coding",
        "analysis",
        "design",
        "reasoning",
        "trading",
        "investing",
        "marketing",
    ]:
        print(f"ERROR: Unknown category '{category}'")
        return False

    if not 1 <= difficulty <= 10:
        print(f"ERROR: difficulty must be 1-10, got {difficulty}")
        return False

    if success_criteria is None:
        success_criteria = []

    if not TASKS_FILE.exists():
        print(f"ERROR: tasks.py not found at {TASKS_FILE}")
        return False

    # Generate new task ID
    task_id = _get_next_task_id(category)

    # Read current file
    content = TASKS_FILE.read_text()

    # Find the last task in this category by looking for the closing ),
    # followed by empty lines, then another ResearchTask or the closing ]
    category_upper = category.upper()
    category_var = f"{category_upper}_TASKS"

    # Find the start of this category's task list
    category_start = content.find(f"{category_var}: list[ResearchTask] = [")
    if category_start == -1:
        print(f"ERROR: Could not find task list for category {category}")
        return False

    # Find the end of this category's task list (the ] that ends it)
    # We need to find the next list definition or the _ALL_TASKS definition
    next_category_start = len(content)
    for next_cat in ["ANALYSIS", "DESIGN", "REASONING", "TRADING", "INVESTING", "MARKETING"]:
        if next_cat == category_upper:
            continue
        next_var = f"{next_cat}_TASKS"
        next_pos = content.find(f"{next_var}: list[ResearchTask] = [", category_start + 1)
        if next_pos != -1 and next_pos < next_category_start:
            next_category_start = next_pos

    # Also check for _ALL_TASKS
    all_tasks_pos = content.find("_ALL_TASKS: list[ResearchTask] = (", category_start + 1)
    if all_tasks_pos != -1 and all_tasks_pos < next_category_start:
        next_category_start = all_tasks_pos

    # Find the closing ] before next_category_start
    search_text = content[category_start:next_category_start]
    last_bracket_pos = search_text.rfind("]")
    if last_bracket_pos == -1:
        print(f"ERROR: Could not find closing bracket for {category_var}")
        return False

    insert_pos = category_start + last_bracket_pos

    # Format new task
    task_def = _format_task_definition(
        task_id, category, prompt, success_criteria, difficulty, max_time_seconds
    )

    # Insert before the closing bracket
    new_content = content[:insert_pos] + task_def + content[insert_pos:]

    # Validate syntax
    if not _validate_python_syntax(new_content):
        print("ERROR: Modified file has invalid Python syntax. Not writing.")
        return False

    # Create backup and write
    try:
        backup_path = _backup_tasks_file()
        TASKS_FILE.write_text(new_content)
        print(f"[OK] Added task {task_id}")
        print(f"     Backup: {backup_path.name}")
        return True
    except Exception as e:
        print(f"ERROR: Failed to write tasks.py: {e}")
        return False


def remove_task(task_id: str) -> bool:
    """
    Remove a task from tasks.py by task_id.

    Args:
        task_id: The task ID to remove (e.g., 'coding-001')

    Returns:
        True if successful, False if task not found.

    Side effects:
        - Creates a backup of tasks.py
        - Modifies tasks.py to remove the task
    """
    if not TASKS_FILE.exists():
        print(f"ERROR: tasks.py not found at {TASKS_FILE}")
        return False

    content = TASKS_FILE.read_text()

    # Find the task_id string to locate the task
    task_marker = f'task_id="{task_id}"'
    marker_pos = content.find(task_marker)

    if marker_pos == -1:
        print(f"ERROR: Task {task_id} not found")
        return False

    # Find the start of ResearchTask( by searching backwards
    search_start = max(0, marker_pos - 500)  # Search back up to 500 chars
    research_task_str = "ResearchTask("
    task_start = content.rfind(research_task_str, search_start, marker_pos)

    if task_start == -1:
        print(f"ERROR: Could not find ResearchTask start for {task_id}")
        return False

    # Now find the matching closing parenthesis
    # Count parens from task_start onwards
    paren_depth = 0
    task_end = -1
    for i in range(task_start, len(content)):
        if content[i] == "(":
            paren_depth += 1
        elif content[i] == ")":
            paren_depth -= 1
            if paren_depth == 0:
                task_end = i + 1
                break

    if task_end == -1:
        print(f"ERROR: Could not find matching closing paren for {task_id}")
        return False

    # Include the trailing comma and whitespace/newline
    end_search = task_end
    while end_search < len(content) and content[end_search] in (" ", "\t"):
        end_search += 1
    if end_search < len(content) and content[end_search] == ",":
        end_search += 1
    # Include trailing newline(s)
    while end_search < len(content) and content[end_search] == "\n":
        end_search += 1

    # Remove the task
    new_content = content[:task_start] + content[end_search:]

    # Validate syntax
    if not _validate_python_syntax(new_content):
        print("ERROR: Modified file has invalid Python syntax. Not writing.")
        return False

    # Create backup and write
    try:
        backup_path = _backup_tasks_file()
        TASKS_FILE.write_text(new_content)
        print(f"[OK] Removed task {task_id}")
        print(f"     Backup: {backup_path.name}")
        return True
    except Exception as e:
        print(f"ERROR: Failed to write tasks.py: {e}")
        return False


def update_success_criteria(task_id: str, new_criteria: List[str]) -> bool:
    """
    Update the success_criteria list for a task.

    Args:
        task_id: The task ID to update
        new_criteria: New list of success criteria strings

    Returns:
        True if successful, False if task not found.

    Side effects:
        - Creates a backup of tasks.py
        - Modifies tasks.py to update the criteria
    """
    if not TASKS_FILE.exists():
        print(f"ERROR: tasks.py not found at {TASKS_FILE}")
        return False

    if not new_criteria:
        print("ERROR: new_criteria cannot be empty")
        return False

    content = TASKS_FILE.read_text()

    # Find the task definition
    pattern = rf'(task_id="{re.escape(task_id)}".*?success_criteria=\[)(.*?)(\])'
    match = re.search(pattern, content, re.DOTALL)

    if not match:
        print(f"ERROR: Task {task_id} not found or criteria not found")
        return False

    # Format new criteria
    criteria_strs = [f'            "{c.replace('"', '\\"')}"' for c in new_criteria]
    criteria_str = ",\n".join(criteria_strs)

    # Construct replacement
    replacement = (
        match.group(1) + "\n" + criteria_str + "\n" + match.group(3)
    )

    new_content = (
        content[: match.start()] + replacement + content[match.end() :]
    )

    # Validate syntax
    if not _validate_python_syntax(new_content):
        print("ERROR: Modified file has invalid Python syntax. Not writing.")
        return False

    # Create backup and write
    try:
        backup_path = _backup_tasks_file()
        TASKS_FILE.write_text(new_content)
        print(f"[OK] Updated success criteria for {task_id}")
        print(f"     Backup: {backup_path.name}")
        return True
    except Exception as e:
        print(f"ERROR: Failed to write tasks.py: {e}")
        return False


def modify_tasks_file(changes: List[Dict[str, Any]]) -> bool:
    """
    Apply multiple modifications to tasks.py from agent suggestions.

    Args:
        changes: List of change dictionaries, each with 'action' and action-specific keys:
            - {'action': 'add', 'category': str, 'prompt': str, 'difficulty': int,
               'success_criteria': list[str], 'max_time_seconds': int}
            - {'action': 'remove', 'task_id': str}
            - {'action': 'update_criteria', 'task_id': str, 'new_criteria': list[str]}

    Returns:
        True if all changes applied successfully, False otherwise.
        If any change fails, stops processing and does NOT apply subsequent changes.

    Side effects:
        - Creates ONE backup before all changes
        - Modifies tasks.py with all changes (or none if any fail)
    """
    if not changes:
        print("ERROR: No changes provided")
        return False

    if not TASKS_FILE.exists():
        print(f"ERROR: tasks.py not found at {TASKS_FILE}")
        return False

    # Create a single backup for all changes
    try:
        backup_path = _backup_tasks_file()
        print(f"[OK] Created backup: {backup_path.name}")
    except Exception as e:
        print(f"ERROR: Could not create backup: {e}")
        return False

    # Apply each change
    for i, change in enumerate(changes):
        action = change.get("action")

        if action == "add":
            result = add_task(
                category=change.get("category"),
                prompt=change.get("prompt"),
                difficulty=change.get("difficulty"),
                success_criteria=change.get("success_criteria"),
                max_time_seconds=change.get("max_time_seconds", 300),
            )
        elif action == "remove":
            result = remove_task(task_id=change.get("task_id"))
        elif action == "update_criteria":
            result = update_success_criteria(
                task_id=change.get("task_id"),
                new_criteria=change.get("new_criteria"),
            )
        else:
            print(f"ERROR: Unknown action '{action}'")
            return False

        if not result:
            print(f"ERROR: Change {i + 1} failed. Stopped processing.")
            return False

    print(f"[OK] Applied {len(changes)} change(s) successfully")
    return True


# ---------------------------------------------------------------------------
# Self-test / demonstration
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 70)
    print("task_modifier.py — Task Modification System")
    print("=" * 70)

    print("\nUsage examples:")
    print()
    print("1. Add a new task:")
    print(
        '   add_task("coding", "Implement a queue data structure", 3,'
    )
    print(
        '                success_criteria=["Correct implementation", "Test cases"])'
    )
    print()
    print("2. Remove a task:")
    print('   remove_task("coding-036")')
    print()
    print("3. Update success criteria:")
    print(
        '   update_success_criteria("coding-001", ["New criterion 1", "New criterion 2"])'
    )
    print()
    print("4. Apply multiple changes:")
    print("   modify_tasks_file([")
    print(
        '       {"action": "add", "category": "analysis", "prompt": "...", "difficulty": 5, ...},'
    )
    print('       {"action": "remove", "task_id": "design-002"},'
    )
    print("   ])")
    print()
