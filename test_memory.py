"""JsonMemory 最小验证脚本。

运行方式：
    python test_memory.py

这个脚本只用于临时验证 agent/memory.py，不属于 Agent 核心逻辑。
"""

import json
import shutil
from pathlib import Path

from agent.memory import JsonMemory


def print_result(name, passed):
    """打印单条验证结果。"""
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name}")


def main():
    """运行 JsonMemory 的最小验证流程。"""
    test_data_dir = Path("data_test_memory")

    # 每次验证前清理测试目录，保证“第一次 load_session”是真正的新建场景。
    if test_data_dir.exists():
        shutil.rmtree(test_data_dir)

    memory = JsonMemory(test_data_dir)

    session = memory.load_session("s1")
    created_ok = (
        session.get("session_id") == "s1"
        and session.get("messages") == []
        and session.get("state") == {}
        and isinstance(session.get("created_at"), str)
        and isinstance(session.get("updated_at"), str)
    )
    print_result('load_session("s1") can create session', created_ok)

    session["messages"].append({"role": "user", "content": "hello"})
    session["state"]["last_task_id"] = "todo_001"
    memory.save_session(session)

    sessions_path = test_data_dir / "sessions.json"
    sessions_data = json.loads(sessions_path.read_text(encoding="utf-8"))
    save_ok = (
        "s1" in sessions_data
        and sessions_data["s1"]["messages"][0]["content"] == "hello"
        and sessions_data["s1"]["state"]["last_task_id"] == "todo_001"
    )
    print_result("save_session(session) writes sessions.json", save_ok)

    trace_item = {
        "step": 1,
        "tool_name": "todo",
        "arguments": {"action": "create", "title": "demo"},
        "result": {"task_id": "todo_001", "title": "demo", "status": "pending"},
        "error": None,
    }
    memory.append_trace("s1", trace_item)

    traces_path = test_data_dir / "traces.json"
    traces_data = json.loads(traces_path.read_text(encoding="utf-8"))
    trace_ok = (
        "s1" in traces_data
        and len(traces_data["s1"]) == 1
        and traces_data["s1"][0]["tool_name"] == "todo"
    )
    print_result('append_trace("s1", trace_item) writes traces.json', trace_ok)

    loaded_again = memory.load_session("s1")
    load_existing_ok = (
        loaded_again.get("session_id") == "s1"
        and loaded_again.get("messages", [])[0]["content"] == "hello"
        and loaded_again.get("state", {}).get("last_task_id") == "todo_001"
    )
    print_result('load_session("s1") can read existing session', load_existing_ok)

    all_passed = created_ok and save_ok and trace_ok and load_existing_ok
    print()
    print("Result:", "all checks passed" if all_passed else "some checks failed")


if __name__ == "__main__":
    main()
