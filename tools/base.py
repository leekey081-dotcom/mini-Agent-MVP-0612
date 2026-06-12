"""工具基础类型。

这个文件只放很薄的一层基础类，方便初学者理解“工具”的共同接口：
所有工具都接收 dict，所有工具都返回 dict。
"""


class BaseTool:
    """所有工具的基础类。

    子类需要实现 run(arguments)。
    """

    name = ""
    description = ""

    def run(self, arguments):
        """执行工具。

        Args:
            arguments (dict): 工具参数。

        Returns:
            dict: 工具结果。失败时返回 {"error": "..."}。
        """
        raise NotImplementedError("tool must implement run(arguments)")
