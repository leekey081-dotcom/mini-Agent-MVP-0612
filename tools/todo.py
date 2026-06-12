"""Todo 任务工具。

这个工具用于支撑跨轮次场景：
第一轮创建任务，第二轮通过 session.state.last_task_id 查询刚才的任务。
"""

import json
from pathlib import Path

from tools.base import BaseTool


class TodoTool(BaseTool):
    """任务管理工具。

    Args:
        memory: 可选的 JsonMemory 实例，用于读取和保存 todos.json。
        data_dir: 未传入 memory 时使用的数据目录。

    支持 action:
        - create
        - get
        - list
        - update
    """

    name = "todo"
    description = "创建、查询、列出和更新待办任务。"

    def __init__(self, memory=None, data_dir="data"):
        """初始化 TodoTool。
        """
        self.memory = memory
        self.data_dir = Path(data_dir)
        self.todos_path = self.data_dir / "todos.json"
        self._ensure_storage()

    def run(self, arguments):
        """执行 todo 操作。

        Args:
            arguments (dict): 至少包含 action 字段。

        Returns:
            dict: 操作结果或错误信息。
        """
        if not isinstance(arguments, dict):
            return {"error": "arguments must be a dict"}

        action = arguments.get("action")
        if action == "create":
            return self.create(arguments.get("title"))
        if action == "get":
            return self.get(arguments.get("task_id"))
        if action == "list":
            return self.list()
        if action == "update":
            return self.update(arguments.get("task_id"), arguments.get("status"))

        return {"error": "unknown todo action"}

    def create(self, title):
        """创建新任务。

        Args:
            title (str): 任务标题。

        Returns:
            dict: 新任务数据。
        """
        if not isinstance(title, str) or not title.strip():
            return {"error": "missing title"}

        todos = self._load_todos()
        task_id = self._next_task_id(todos)
        task = {
            "task_id": task_id,
            "title": title.strip(),
            "status": "pending",
        }
        todos[task_id] = task
        self._save_todos(todos)
        return task

    def get(self, task_id):
        """查询单个任务。

        Args:
            task_id (str): 任务 ID。

        Returns:
            dict: 任务数据或错误信息。
        """
        if not isinstance(task_id, str) or not task_id:
            return {"error": "missing task_id"}

        todos = self._load_todos()
        task = todos.get(task_id)
        if not isinstance(task, dict):
            return {"error": f"task not found: {task_id}"}
        return task

    def list(self):
        """列出全部任务。

        Returns:
            dict: 包含 todos 列表的字典。
        """
        todos = self._load_todos()
        return {"todos": list(todos.values())}

    def update(self, task_id, status):
        """更新任务状态。

        Args:
            task_id (str): 任务 ID。
            status (str): 新状态，例如 pending / done。

        Returns:
            dict: 更新后的任务数据或错误信息。
        """
        if not isinstance(task_id, str) or not task_id:
            return {"error": "missing task_id"}
        if not isinstance(status, str) or not status:
            return {"error": "missing status"}

        todos = self._load_todos()
        task = todos.get(task_id)
        if not isinstance(task, dict):
            return {"error": f"task not found: {task_id}"}

        task["status"] = status
        todos[task_id] = task
        self._save_todos(todos)
        return task

    def _next_task_id(self, todos):
        """生成下一个任务 ID。

        Args:
            todos (dict): 当前所有任务。

        Returns:
            str: 新任务 ID，例如 todo_001。
        """
        max_number = 0

        for task_id in todos:
            if not isinstance(task_id, str) or not task_id.startswith("todo_"):
                continue
            try:
                number = int(task_id.split("_", 1)[1])
            except ValueError:
                continue
            max_number = max(max_number, number)

        return f"todo_{max_number + 1:03d}"

    def _ensure_storage(self):
        """确保 data 目录和 todos.json 存在。"""
        if self.memory is not None:
            return

        self.data_dir.mkdir(parents=True, exist_ok=True)
        if not self.todos_path.exists():
            self._write_json(self.todos_path, {})

    def _load_todos(self):
        """读取 todo 数据，失败时返回空字典。"""
        if self.memory is not None:
            todos = self.memory.load_todos()
            return todos if isinstance(todos, dict) else {}

        try:
            if not self.todos_path.exists():
                self._write_json(self.todos_path, {})
                return {}
            text = self.todos_path.read_text(encoding="utf-8").strip()
            if not text:
                return {}
            data = json.loads(text)
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _save_todos(self, todos):
        """保存 todo 数据，写入失败时静默返回错误字典由调用方决定。"""
        if self.memory is not None:
            self.memory.save_todos(todos)
            return

        self._write_json(self.todos_path, todos)

    def _write_json(self, path, data):
        """写入 JSON 文件。"""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            return


def todo(arguments, memory=None):
    """函数式工具入口。

    Args:
        arguments (dict): 工具参数。
        memory: JsonMemory 实例。

    Returns:
        dict: 工具结果。
    """
    return TodoTool(memory=memory).run(arguments)
