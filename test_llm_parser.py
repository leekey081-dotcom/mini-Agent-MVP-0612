"""真实 LLM 输出与 Parser 联调脚本。

运行方式：
    python test_llm_parser.py

目标：
    验证 llm_client.chat(messages) 返回的原始文本，
    是否可以被 parser.parse(text) 正确解析为 final 动作。
"""

from agent.llm_client import LLMClient
from agent.parser import LLMResponseParser


def main():
    """调用真实 LLM，然后用 parser 解析模型输出。"""
    llm_client = LLMClient()
    parser = LLMResponseParser()

    messages = [
        {
            "role": "system",
            "content": (
                "你是一个测试用助手。"
                "你必须只输出严格 JSON，不要输出 Markdown，不要输出解释文字。"
                "JSON 格式必须是："
                '{"type": "final", "answer": "..."}'
            ),
        },
        {
            "role": "user",
            "content": "你好，请直接回答一句欢迎语",
        },
    ]

    llm_text = llm_client.chat(messages)
    print("Raw LLM output:")
    print(llm_text)
    print()

    parse_result = parser.parse(llm_text)
    print("Parse result:")
    print("ok:", parse_result.ok)
    print("action:", parse_result.action)
    print("error:", parse_result.error)

    if not parse_result.ok:
        print()
        print("Parser error reason:", parse_result.error)


if __name__ == "__main__":
    main()
