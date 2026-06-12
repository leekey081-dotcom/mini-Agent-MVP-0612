"""工具调用 Trace 结构。

虽然第一版 trace 可以由 memory.py 写入文件，这个模块仍然保留清晰的数据结构，
方便 runtime 创建统一格式的 trace_item。
"""


class TraceRecorder:
    """Trace 记录辅助类。

    Args:
        memory: 负责实际持久化 trace 的 JsonMemory。

    TODO:
        - 封装 trace_item 的创建逻辑。
        - 调用 memory.append_trace(...) 保存。
    """

    def __init__(self, memory):
        """初始化 TraceRecorder。

        TODO:
            - 保存 memory。
        """
        raise NotImplementedError("TODO: initialize trace recorder")

    def record_tool_call(self, session_id, step, tool_name, arguments, result=None, error=None):
        """记录一次工具调用。

        Args:
            session_id (str): 会话 ID。
            step (int): 当前 Agent 步骤。
            tool_name (str): 工具名称。
            arguments (dict): 工具参数。
            result (dict | None): 工具成功返回值。
            error (str | None): 工具错误信息。

        Returns:
            dict: 被写入的 trace_item。

        TODO:
            - 创建 trace_item。
            - 调用 memory.append_trace。
            - 返回 trace_item，方便 CLI 展示。
        """
        raise NotImplementedError("TODO: record tool trace")


def build_trace_item(step, tool_name, arguments, result=None, error=None):
    """构造统一格式的 trace 字典。

    Args:
        step (int): 当前 Agent 步骤。
        tool_name (str): 工具名称。
        arguments (dict): 工具参数。
        result (dict | None): 工具返回值。
        error (str | None): 错误信息。

    Returns:
        dict: trace_item。

    TODO:
        - 返回包含 step、tool_name、arguments、result、error 的字典。
        - 后续可以加入 timestamp。
    """
    raise NotImplementedError("TODO: build trace item")
