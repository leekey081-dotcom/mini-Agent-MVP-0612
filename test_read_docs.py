"""read_docs 工具最小验证脚本。

运行方式：
    python test_read_docs.py
"""

from tools.read_docs import read_docs
from tools.registry import ToolRegistry


def print_result(name, passed):
    """打印单条验证结果。"""
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name}")


def main():
    """验证 read_docs 的 list/read/search 和安全检查。"""
    list_result = read_docs({"action": "list"})
    list_ok = (
        isinstance(list_result.get("documents"), list)
        and "agent_intro.txt" in list_result["documents"]
        and "project_notes.txt" in list_result["documents"]
    )
    print_result("read_docs list returns example docs", list_ok)

    read_result = read_docs({"action": "read", "filename": "agent_intro.txt"})
    read_ok = (
        read_result.get("filename") == "agent_intro.txt"
        and "Agent" in read_result.get("content", "")
    )
    print_result("read_docs read returns file content", read_ok)

    search_result = read_docs({"action": "search", "query": "Agent"})
    search_ok = (
        search_result.get("query") == "Agent"
        and isinstance(search_result.get("matches"), list)
        and len(search_result["matches"]) > 0
    )
    print_result("read_docs search returns matches", search_ok)

    missing_result = read_docs({"action": "read", "filename": "missing.txt"})
    missing_ok = "error" in missing_result
    print_result("read_docs missing file returns error", missing_ok)

    unsafe_result = read_docs({"action": "read", "filename": "../.env"})
    unsafe_ok = "error" in unsafe_result
    print_result("read_docs rejects unsafe path", unsafe_ok)

    registry = ToolRegistry()
    registry_result = registry.execute(
        "read_docs",
        {"action": "read", "filename": "project_notes.txt"},
    )
    registry_ok = (
        registry_result.get("filename") == "project_notes.txt"
        and "Mini Agent Runtime MVP" in registry_result.get("content", "")
    )
    print_result("registry dispatches read_docs", registry_ok)

    all_passed = all([list_ok, read_ok, search_ok, missing_ok, unsafe_ok, registry_ok])
    print()
    print("Result:", "all checks passed" if all_passed else "some checks failed")


if __name__ == "__main__":
    main()
