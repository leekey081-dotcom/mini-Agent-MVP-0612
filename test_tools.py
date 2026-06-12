"""tools 最小验证脚本。

运行方式：
    python test_tools.py

这个脚本只用于临时验证工具系统，不属于 Agent 核心逻辑。
"""

import shutil
from pathlib import Path

from tools.calculator import calculator
from tools.mock_search import mock_search
from tools.registry import ToolRegistry
from tools.todo import TodoTool


class InMemoryTodoStore:
    """给 registry 测试用的极简内存存储，避免污染正式 data/todos.json。"""

    def __init__(self):
        self.todos = {}

    def load_todos(self):
        """返回当前 todos。"""
        return self.todos

    def save_todos(self, todos):
        """保存当前 todos。"""
        self.todos = todos


def print_result(name, passed):
    """打印单条验证结果。"""
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name}")


def main():
    """运行工具系统的最小验证流程。"""
    calc_result = calculator({"expression": "1 + 2 * 3"})
    calc_ok = calc_result.get("result") == 7
    print_result("calculator computes 1 + 2 * 3", calc_ok)

    calc_missing = calculator({})
    calc_missing_ok = calc_missing.get("error") == "missing expression"
    print_result("calculator missing expression returns error", calc_missing_ok)

    search_result = mock_search({"query": "Agent 是什么"})
    search_ok = isinstance(search_result.get("results"), list) and len(search_result["results"]) > 0
    print_result("mock_search returns results", search_ok)

    test_data_dir = Path("data_test_tools")
    if test_data_dir.exists():
        shutil.rmtree(test_data_dir)

    todo_tool = TodoTool(data_dir=test_data_dir)

    created = todo_tool.run({"action": "create", "title": "明天阅读论文"})
    create_ok = created.get("task_id") == "todo_001" and created.get("status") == "pending"
    print_result("todo create returns top-level task_id", create_ok)

    task_id = created.get("task_id")
    got = todo_tool.run({"action": "get", "task_id": task_id})
    get_ok = got.get("task_id") == task_id and got.get("title") == "明天阅读论文"
    print_result("todo get reads created task", get_ok)

    updated = todo_tool.run({"action": "update", "task_id": task_id, "status": "done"})
    update_ok = updated.get("task_id") == task_id and updated.get("status") == "done"
    print_result("todo update changes status", update_ok)

    listed = todo_tool.run({"action": "list"})
    list_ok = isinstance(listed.get("todos"), list) and len(listed["todos"]) == 1
    print_result("todo list returns tasks", list_ok)

    registry = ToolRegistry(memory=InMemoryTodoStore())
    registry_calc = registry.execute("calculator", {"expression": "1 + 2 * 3"})
    registry_ok = registry_calc.get("result") == 7
    print_result("registry.execute dispatches calculator", registry_ok)

    unknown = registry.execute("unknown_tool", {})
    unknown_ok = unknown.get("error") == "unknown tool: unknown_tool"
    print_result("registry unknown tool returns error", unknown_ok)

    all_passed = all(
        [
            calc_ok,
            calc_missing_ok,
            search_ok,
            create_ok,
            get_ok,
            update_ok,
            list_ok,
            registry_ok,
            unknown_ok,
        ]
    )
    print()
    print("Result:", "all checks passed" if all_passed else "some checks failed")


if __name__ == "__main__":
    main()
