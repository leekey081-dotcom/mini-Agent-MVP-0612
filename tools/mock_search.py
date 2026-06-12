"""模拟搜索工具。

这个工具不联网，使用内置知识库返回简单搜索结果。
"""

from tools.base import BaseTool


class MockSearchTool(BaseTool):
    """基于内置字典的搜索工具。

    这是 mock 工具，不会联网。
    """

    name = "mock_search"
    description = "使用本地模拟数据搜索 Agent、LLM、runtime、tool、session 等概念。"

    def __init__(self):
        """初始化模拟知识库。
        """
        self.index = {
            "agent": "Agent 是能够根据目标自主决策、调用工具并完成任务的系统。",
            "llm": "LLM 是大语言模型，可以根据上下文生成文本或结构化输出。",
            "runtime": "Runtime 负责组织 Agent 的主循环，包括调用模型、执行工具和处理结果。",
            "tool": "Tool 是 Agent 可以调用的外部能力，例如计算器、搜索或任务管理。",
            "session": "Session 用于保存多轮对话历史和跨轮次状态。",
        }

    def run(self, arguments):
        """执行模拟搜索。

        Args:
            arguments (dict): 包含 query 的参数字典。

        Returns:
            dict: 形如 {"results": [...]} 的结果。
        """
        if not isinstance(arguments, dict):
            return {"error": "arguments must be a dict"}

        query = arguments.get("query", "")
        if not isinstance(query, str):
            return {"error": "query must be a string"}

        normalized = query.lower()
        results = []

        for keyword, text in self.index.items():
            if keyword in normalized or keyword in query:
                results.append(text)

        return {"query": query, "results": results}


def mock_search(arguments):
    """函数式工具入口。

    Args:
        arguments (dict): 工具参数。

    Returns:
        dict: 搜索结果。
    """
    return MockSearchTool().run(arguments)
