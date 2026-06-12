"""真实 LLMClient 最小验证脚本。

运行方式：
    python test_llm_client.py

运行前需要配置环境变量：
    LLM_BASE_URL
    LLM_API_KEY
    LLM_MODEL

这个脚本只验证 llm_client.chat(messages) 能返回文本，
不测试 parser、runtime 或工具调用。
"""

from agent.llm_client import LLMClient


def main():
    """调用一次真实 LLM API，并打印返回文本。"""
    client = LLMClient()
    messages = [
        {
            "role": "system",
            "content": "你只输出 JSON，不要输出 Markdown。",
        },
        {
            "role": "user",
            "content": '请返回 {"type": "final", "answer": "hello"}',
        },
    ]

    text = client.chat(messages)
    print("LLM returned:")
    print(text)


if __name__ == "__main__":
    main()
