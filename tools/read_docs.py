"""本地文档读取工具。

read_docs 只允许访问 data/docs/ 目录下的文件，避免通过 ../ 读取项目外部内容。
"""

from pathlib import Path

from tools.base import BaseTool


class ReadDocsTool(BaseTool):
    """读取和搜索本地示例文档的工具。

    支持 action:
        - list: 列出可读文档
        - read: 读取指定文档
        - search: 按关键词搜索文档内容
    """

    name = "read_docs"
    description = "列出、读取或搜索 data/docs/ 下的本地文档。"

    def __init__(self, docs_dir="data/docs"):
        """初始化 read_docs 工具。"""
        self.docs_dir = Path(docs_dir)
        self.docs_dir.mkdir(parents=True, exist_ok=True)

    def run(self, arguments):
        """执行文档操作。

        Args:
            arguments (dict): 工具参数，必须包含 action。

        Returns:
            dict: 工具结果，失败时返回 {"error": "..."}。
        """
        if not isinstance(arguments, dict):
            return {"error": "arguments must be a dict"}

        action = arguments.get("action")
        if action == "list":
            return self.list_docs()
        if action == "read":
            return self.read(arguments.get("filename"))
        if action == "search":
            return self.search(arguments.get("query"))

        return {"error": "unknown read_docs action"}

    def list_docs(self):
        """列出 data/docs/ 下的可读文件。"""
        try:
            docs = sorted(
                path.name
                for path in self.docs_dir.iterdir()
                if path.is_file() and not path.name.startswith(".")
            )
        except OSError as exc:
            return {"error": f"failed to list docs: {exc}"}

        return {"documents": docs}

    def read(self, filename):
        """读取指定文档内容。"""
        path_or_error = self._safe_doc_path(filename)
        if isinstance(path_or_error, dict):
            return path_or_error

        try:
            content = path_or_error.read_text(encoding="utf-8")
        except OSError as exc:
            return {"error": f"failed to read file: {exc}"}

        return {"filename": path_or_error.name, "content": content}

    def search(self, query):
        """按关键词搜索所有文档。"""
        if not isinstance(query, str) or not query.strip():
            return {"error": "missing query"}

        query_text = query.strip()
        query_lower = query_text.lower()
        matches = []

        for filename in self.list_docs().get("documents", []):
            read_result = self.read(filename)
            content = read_result.get("content", "")
            if query_lower in content.lower():
                matches.append(
                    {
                        "filename": filename,
                        "snippet": self._build_snippet(content, query_text),
                    }
                )

        return {"query": query_text, "matches": matches}

    def _safe_doc_path(self, filename):
        """返回安全的文档路径，或错误字典。

        只允许读取 data/docs/ 下的直接文件，不允许子目录和 ../ 路径。
        """
        if not isinstance(filename, str) or not filename.strip():
            return {"error": "missing filename"}

        candidate = Path(filename)
        if candidate.name != filename:
            return {"error": "invalid filename"}

        docs_root = self.docs_dir.resolve()
        path = (self.docs_dir / filename).resolve()

        if path.parent != docs_root:
            return {"error": "invalid filename"}
        if not path.exists() or not path.is_file():
            return {"error": f"file not found: {filename}"}

        return path

    def _build_snippet(self, content, query):
        """生成简单搜索摘要。"""
        index = content.lower().find(query.lower())
        if index == -1:
            return content[:120]

        start = max(index - 40, 0)
        end = min(index + len(query) + 80, len(content))
        return content[start:end].strip()


def read_docs(arguments):
    """函数式工具入口。"""
    return ReadDocsTool().run(arguments)
