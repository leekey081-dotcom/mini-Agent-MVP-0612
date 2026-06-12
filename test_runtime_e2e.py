"""Fake LLM 端到端验证脚本。

运行方式：
    python test_runtime_e2e.py

这个脚本不调用真实 LLM API，只用 FakeLLMClient 验证核心链路：
用户输入 -> runtime -> fake LLM tool_call -> todo 工具 -> trace/memory
-> fake LLM final -> runtime 返回最终答案。
"""

import json
import shutil
from pathlib import Path

from agent.memory import JsonMemory
from agent.parser import LLMResponseParser
from agent.runtime import AgentRuntime
from tools.registry import ToolRegistry


class FakeLLMClient:
    """用于端到端测试的假 LLM。

    第一次 chat 返回 todo create 的 tool_call。
    第二次 chat 返回 final answer。
    """

    def __init__(self):
        """记录 chat 被调用的次数。"""
        self.call_count = 0

    def chat(self, messages):
        """模拟 LLM 返回 JSON 字符串。

        Args:
            messages (list[dict]): runtime 构造的对话消息。

        Returns:
            str: JSON 字符串，交给真实 parser 解析。
        """
        self.call_count += 1

        if self.call_count == 1:
            return json.dumps(
                {
                    "type": "tool_call",
                    "tool_name": "todo",
                    "arguments": {
                        "action": "create",
                        "title": "明天阅读 SVRG 论文",
                    },
                },
                ensure_ascii=False,
            )

        return json.dumps(
            {
                "type": "final",
                "answer": "已为你创建任务：明天阅读 SVRG 论文。",
            },
            ensure_ascii=False,
        )


def print_result(name, passed):
    """打印单条验证结果。"""
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name}")


def main():
    """运行 fake LLM 端到端验证。"""
    test_data_dir = Path("data_test_runtime_e2e")

    # 只清理本脚本专用测试目录，不影响项目正式 data/ 目录。
    if test_data_dir.exists():
        shutil.rmtree(test_data_dir)

    memory = JsonMemory(test_data_dir)
    parser = LLMResponseParser()
    llm_client = FakeLLMClient()
    tool_registry = ToolRegistry(memory=memory)
    runtime = AgentRuntime(
        llm_client=llm_client,
        parser=parser,
        memory=memory,
        tool_registry=tool_registry,
        max_steps=5,
    )

    result = runtime.run_turn("s1", "帮我创建一个任务：明天阅读 SVRG 论文")
    answer = result.get("answer")

    session = memory.load_session("s1")
    traces = memory.load_traces("s1")
    todos = memory.load_todos()

    last_task_id = session.get("state", {}).get("last_task_id")
    created_task = todos.get(last_task_id)

    answer_ok = answer == "已为你创建任务：明天阅读 SVRG 论文。"
    state_ok = isinstance(last_task_id, str) and last_task_id.startswith("todo_")
    trace_ok = (
        len(traces) == 1
        and traces[0].get("tool_name") == "todo"
        and traces[0].get("error") is None
    )
    todo_ok = (
        isinstance(created_task, dict)
        and created_task.get("title") == "明天阅读 SVRG 论文"
        and created_task.get("status") == "pending"
    )

    print("Runtime answer:", answer)
    print("Session last_task_id:", last_task_id)
    print("Trace count:", len(traces))
    print("Todo count:", len(todos))
    print()

    print_result("runtime returns final answer", answer_ok)
    print_result("session.state.last_task_id is written", state_ok)
    print_result("traces.json receives one todo trace", trace_ok)
    print_result("todos.json receives created task", todo_ok)

    all_passed = answer_ok and state_ok and trace_ok and todo_ok
    print()
    print("Result:", "all checks passed" if all_passed else "some checks failed")


if __name__ == "__main__":
    main()
