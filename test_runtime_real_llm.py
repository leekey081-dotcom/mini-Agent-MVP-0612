"""真实 LLM 的 AgentRuntime 端到端测试。

运行方式：
    python test_runtime_real_llm.py

目标：
    用户输入 -> 真实 LLM 输出 tool_call -> parser 解析 -> runtime 调用 todo
    -> 写 trace -> 写 session.state.last_task_id -> 再次调用真实 LLM -> final answer。

说明：
    本脚本会写入正式 data/ 目录，但不会清空已有数据。
"""

import json
from pathlib import Path

import agent.runtime as runtime_module
from agent.llm_client import LLMClient
from agent.memory import JsonMemory
from agent.parser import LLMResponseParser
from agent.runtime import AgentRuntime
from tools.registry import ToolRegistry


SESSION_ID = "real_llm_e2e"
USER_INPUT = "帮我创建一个任务：明天阅读 SVRG 论文"


def build_test_prompt():
    """返回更严格的测试 prompt。

    这里只在测试脚本进程内替换 runtime 使用的 prompt 函数，
    不修改 agent/runtime.py 或 agent/prompts.py 文件。
    """
    return """
你是一个最小可用 Agent。你必须只输出严格 JSON。
不要输出 Markdown，不要输出解释文字，不要使用代码块。

你只能输出两种 JSON：

1. 最终回答：
{"type": "final", "answer": "..."}

2. 调用工具：
{"type": "tool_call", "tool_name": "...", "arguments": {...}}

可用工具：

- todo：管理任务。
  create 参数：
  {"action": "create", "title": "..."}
  get 参数：
  {"action": "get", "task_id": "..."}
  list 参数：
  {"action": "list"}
  update 参数：
  {"action": "update", "task_id": "...", "status": "..."}

规则：
- 当用户要求创建任务时，第一步必须调用 todo 工具，action=create。
- 收到工具执行结果后，再输出 final，总结已创建的任务。
- 如果当前 session state 中有 last_task_id，用户问“刚才的任务”时可以用 todo get 查询。
""".strip()


def read_json(path):
    """安全读取 JSON 文件，失败时返回空字典。"""
    try:
        text = Path(path).read_text(encoding="utf-8").strip()
        if not text:
            return {}
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def main():
    """运行真实 LLM 端到端测试并打印关键结果。"""
    # 只影响当前测试脚本进程，不修改核心模块文件。
    runtime_module.build_system_prompt = build_test_prompt

    memory = JsonMemory("data")
    parser = LLMResponseParser()
    llm_client = LLMClient()
    tool_registry = ToolRegistry(memory=memory)
    runtime = AgentRuntime(
        llm_client=llm_client,
        parser=parser,
        memory=memory,
        tool_registry=tool_registry,
        max_steps=5,
    )

    traces_before = memory.load_traces(SESSION_ID)
    result = runtime.run_turn(SESSION_ID, USER_INPUT)
    traces_after = memory.load_traces(SESSION_ID)
    new_traces = traces_after[len(traces_before) :]

    session = memory.load_session(SESSION_ID)
    last_task_id = session.get("state", {}).get("last_task_id")

    todos = read_json("data/todos.json")
    created_task = todos.get(last_task_id)

    print("Final answer:")
    print(result.get("answer"))
    print()

    print("Runtime error:")
    print(result.get("error"))
    print()

    print("session.state.last_task_id:")
    print(last_task_id)
    print()

    print("Created task from data/todos.json:")
    print(json.dumps(created_task, ensure_ascii=False, indent=2))
    print()

    print("New trace items from data/traces.json:")
    print(json.dumps(new_traces, ensure_ascii=False, indent=2))
    print()

    if result.get("error"):
        print("Notice:")
        print("如果错误来自 parser，通常说明真实 LLM 没有输出合法 JSON，这是 prompt 约束问题。")
        print("建议先调整测试脚本中的 prompt，不要直接大改 runtime。")
    elif not last_task_id or not new_traces or not created_task:
        print("Notice:")
        print("链路没有完整产生任务、trace 或 last_task_id。")
        print("如果 LLM 没有先输出 tool_call，这通常是 prompt 约束问题。")
    else:
        print("Result: real LLM runtime e2e finished")


if __name__ == "__main__":
    main()
