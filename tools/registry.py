"""工具注册中心。

Runtime 只和 ToolRegistry 交互，不直接依赖具体工具文件。
"""

from tools.calculator import calculator
from tools.mock_search import mock_search
from tools.read_docs import read_docs
from tools.todo import todo


class ToolRegistry:
    """维护工具名到工具函数的映射。"""

    def __init__(self, memory=None):
        """初始化工具表。

        Args:
            memory: 可选 JsonMemory，todo 工具可以用它读写 todos.json。
        """
        self.memory = memory
        self.tools = {}

        self.register("calculator", calculator, "计算简单四则运算表达式。")
        self.register("mock_search", mock_search, "使用本地模拟数据搜索概念说明。")
        self.register("read_docs", read_docs, "列出、读取或搜索 data/docs/ 下的本地文档。")
        self.register("todo", lambda arguments: todo(arguments, memory=self.memory), "管理待办任务。")

    def register(self, name, func, description=""):
        """注册一个工具。

        Args:
            name (str): 工具名称。
            func (callable): 工具函数，接收 arguments 字典。
            description (str): 工具说明，后续可用于 prompt。

        TODO:
            - 校验 name 不为空。
            - 保存 func 和 description。
        """
        if not isinstance(name, str) or not name:
            return {"error": "tool name must be a non-empty string"}
        if not callable(func):
            return {"error": "tool func must be callable"}

        self.tools[name] = {
            "func": func,
            "description": description,
        }
        return {"ok": True}

    def execute(self, tool_name, arguments):
        """按名称执行工具。

        Args:
            tool_name (str): 工具名称。
            arguments (dict): 工具参数。

        Returns:
            dict: 工具返回值，或统一格式的错误信息。
        """
        tool = self.tools.get(tool_name)
        if tool is None:
            return {"error": f"unknown tool: {tool_name}"}

        if not isinstance(arguments, dict):
            return {"error": "arguments must be a dict"}

        try:
            result = tool["func"](arguments)
        except Exception as exc:
            return {"error": f"tool execution failed: {exc}"}

        if not isinstance(result, dict):
            return {"error": "tool returned non-dict result"}

        return result

    def list_tools(self):
        """列出可用工具。

        Returns:
            list[dict]: 每个工具的 name 和 description。

        TODO:
            - 返回工具元信息，后续可用于动态生成 prompt。
        """
        return [
            {"name": name, "description": meta.get("description", "")}
            for name, meta in self.tools.items()
        ]


def create_default_registry(memory=None):
    """创建默认工具注册中心。

    Args:
        memory: todo 工具需要访问的存储对象。

    Returns:
        ToolRegistry: 已注册默认工具的注册中心。

    TODO:
        - 实例化 ToolRegistry。
        - 注册 calculator、mock_search、todo。
    """
    return ToolRegistry(memory=memory)
