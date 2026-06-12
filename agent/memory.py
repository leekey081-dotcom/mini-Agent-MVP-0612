"""JSON 文件记忆存储。

Memory 负责管理：
- data/sessions.json
- data/todos.json
- data/traces.json

第一版使用 JSON 文件，方便初学者阅读和调试。
"""

import json
from datetime import datetime, timezone
from pathlib import Path


class JsonMemory:
    """基于 JSON 文件的简单持久化存储。

    Args:
        data_dir: 数据目录，默认使用 "data"。

    TODO:
        - 自动创建 data 目录。
        - 自动初始化 sessions.json、todos.json、traces.json。
        - 提供 session、todo、trace 的读写方法。
    """

    def __init__(self, data_dir="data"):
        """初始化存储对象。

        Args:
            data_dir (str): 数据目录路径。
        """
        self.data_dir = Path(data_dir)
        self.sessions_path = self.data_dir / "sessions.json"
        self.todos_path = self.data_dir / "todos.json"
        self.traces_path = self.data_dir / "traces.json"
        self.ensure_storage()

    def ensure_storage(self):
        """确保数据目录和 JSON 文件存在。

        如果目录或文件不存在，会自动创建。
        如果文件存在但内容为空，后续读取时也会被当成空对象处理。
        """
        self.data_dir.mkdir(parents=True, exist_ok=True)

        for path in (self.sessions_path, self.todos_path, self.traces_path):
            if not path.exists():
                self._write_json(path, {})

    def load_session(self, session_id):
        """读取一个 session，不存在时返回默认 session。

        Args:
            session_id (str): 会话 ID。

        Returns:
            dict: session 数据，包含 session_id、messages、state。
        """
        sessions = self._read_json(self.sessions_path)
        session = sessions.get(session_id)

        if isinstance(session, dict):
            return self._normalize_session(session_id, session)

        now = self._now()
        session = {
            "session_id": session_id,
            "messages": [],
            "state": {},
            "created_at": now,
            "updated_at": now,
        }

        sessions[session_id] = session
        self._write_json(self.sessions_path, sessions)
        return session

    def save_session(self, session):
        """保存一个 session。

        Args:
            session (dict): 要保存的 session。
        """
        if not isinstance(session, dict):
            return

        session_id = session.get("session_id")
        if not session_id:
            return

        sessions = self._read_json(self.sessions_path)
        normalized = self._normalize_session(session_id, session)
        normalized["updated_at"] = self._now()
        sessions[session_id] = normalized
        self._write_json(self.sessions_path, sessions)

    def append_message(self, session_id, role, content):
        """向 session 追加一条对话消息。

        Args:
            session_id (str): 会话 ID。
            role (str): user / assistant / tool。
            content (str): 消息内容。

        TODO:
            - 加载 session。
            - 追加消息。
            - 保存 session。
        """
        session = self.load_session(session_id)
        session["messages"].append({"role": role, "content": content})
        self.save_session(session)

    def load_todos(self):
        """读取所有 todo 任务。

        Returns:
            dict: 以 task_id 为 key 的任务字典。

        TODO:
            - 读取 todos.json。
        """
        return self._read_json(self.todos_path)

    def save_todos(self, todos):
        """保存所有 todo 任务。

        Args:
            todos (dict): 任务数据。

        TODO:
            - 写回 todos.json。
        """
        if not isinstance(todos, dict):
            todos = {}
        self._write_json(self.todos_path, todos)

    def append_trace(self, session_id, trace_item):
        """追加一条工具调用 trace。

        Args:
            session_id (str): 会话 ID。
            trace_item (dict): 包含 step、tool_name、arguments、result、error。
        """
        traces = self._read_json(self.traces_path)

        if not isinstance(traces.get(session_id), list):
            traces[session_id] = []

        item = trace_item if isinstance(trace_item, dict) else {"error": "invalid trace item"}
        traces[session_id].append(item)
        self._write_json(self.traces_path, traces)

    def load_traces(self, session_id):
        """读取某个 session 的 trace 列表。

        Args:
            session_id (str): 会话 ID。

        Returns:
            list[dict]: trace 列表。

        TODO:
            - 从 traces.json 中读取指定 session 的 trace。
        """
        traces = self._read_json(self.traces_path)
        session_traces = traces.get(session_id, [])
        if not isinstance(session_traces, list):
            return []
        return session_traces

    def _read_json(self, path):
        """读取 JSON 文件。

        Args:
            path (str): JSON 文件路径。

        Returns:
            dict: JSON 内容。

        说明：
            这里故意把异常吞掉并返回空字典。
            对这个 MVP 来说，存储层不应该让 Agent 主流程直接崩溃。
        """
        path = Path(path)

        try:
            if not path.exists():
                self._write_json(path, {})
                return {}

            text = path.read_text(encoding="utf-8").strip()
            if not text:
                return {}

            data = json.loads(text)
            if isinstance(data, dict):
                return data

            return {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _write_json(self, path, data):
        """写入 JSON 文件。

        Args:
            path (str): JSON 文件路径。
            data (dict): 要写入的数据。

        说明：
            写入失败时不向上抛异常，避免 CLI 因为文件系统小问题直接退出。
        """
        path = Path(path)

        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            return

    def _normalize_session(self, session_id, session):
        """补齐 session 的必要字段。

        Args:
            session_id (str): 会话 ID。
            session (dict): 从文件读取或外部传入的 session。

        Returns:
            dict: 至少包含 session_id、messages、state、created_at、updated_at。
        """
        now = self._now()

        if not isinstance(session, dict):
            session = {}

        session.setdefault("session_id", session_id)
        session.setdefault("messages", [])
        session.setdefault("state", {})
        session.setdefault("created_at", now)
        session.setdefault("updated_at", now)

        if not isinstance(session["messages"], list):
            session["messages"] = []
        if not isinstance(session["state"], dict):
            session["state"] = {}

        return session

    def _now(self):
        """返回 UTC ISO 时间字符串。"""
        return datetime.now(timezone.utc).isoformat()
