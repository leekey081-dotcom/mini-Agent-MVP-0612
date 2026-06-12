"""LLMResponseParser 最小验证脚本。

运行方式：
    python test_parser.py

这个脚本只用于临时验证 agent/parser.py。
"""

from agent.parser import LLMResponseParser


def print_result(name, passed):
    """打印单条验证结果。"""
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name}")


def main():
    """运行 parser 的最小验证流程。"""
    parser = LLMResponseParser()

    final_text = '{"type": "final", "answer": "这是最终回答"}'
    final_result = parser.parse(final_text)
    print_result(
        "parse final JSON",
        final_result.ok
        and final_result.action["type"] == "final"
        and final_result.action["answer"] == "这是最终回答",
    )

    tool_text = (
        '{"type": "tool_call", "tool_name": "calculator", '
        '"arguments": {"expression": "1 + 1"}}'
    )
    tool_result = parser.parse(tool_text)
    print_result(
        "parse tool_call JSON",
        tool_result.ok
        and tool_result.action["type"] == "tool_call"
        and tool_result.action["tool_name"] == "calculator"
        and tool_result.action["arguments"]["expression"] == "1 + 1",
    )

    markdown_text = """```json
{
  "type": "tool_call",
  "tool_name": "calculator",
  "arguments": {
    "expression": "1 + 1"
  }
}
```"""
    markdown_result = parser.parse(markdown_text)
    print_result(
        "parse markdown json block",
        markdown_result.ok
        and markdown_result.action["tool_name"] == "calculator",
    )

    mixed_text = """我准备调用工具：
{
  "type": "final",
  "answer": "混合文本中的 JSON"
}
请继续。"""
    mixed_result = parser.parse(mixed_text)
    print_result(
        "parse JSON inside mixed text",
        mixed_result.ok
        and mixed_result.action["answer"] == "混合文本中的 JSON",
    )

    invalid_result = parser.parse('{"type": "final", "answer": ')
    print_result(
        "invalid JSON returns ok=False",
        not invalid_result.ok and invalid_result.error is not None,
    )

    missing_field_result = parser.parse('{"type": "final"}')
    print_result(
        "missing required field returns ok=False",
        not missing_field_result.ok and missing_field_result.error is not None,
    )

    all_passed = all(
        [
            final_result.ok,
            tool_result.ok,
            markdown_result.ok,
            mixed_result.ok,
            not invalid_result.ok,
            not missing_field_result.ok,
        ]
    )
    print()
    print("Result:", "all checks passed" if all_passed else "some checks failed")


if __name__ == "__main__":
    main()
