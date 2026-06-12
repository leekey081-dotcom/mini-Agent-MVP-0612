"""命令行入口。

这个文件只负责和用户交互：
1. 读取 session_id；
2. 循环接收用户输入；
3. 调用 AgentRuntime；
4. 打印最终回答。

TODO:
    - 实现 argparse 参数解析。
    - 初始化 Memory、LLMClient、ToolRegistry、AgentRuntime。
    - 支持 exit / quit 退出命令。
    - 可选打印本轮工具调用 trace。
"""

import argparse
import json
import os

from agent.llm_client import LLMClient
from agent.memory import JsonMemory
from agent.parser import LLMResponseParser
from agent.runtime import AgentRuntime
from tools.registry import ToolRegistry


EXIT_COMMANDS = {"exit", "quit", "q"}


def parse_args():
    """解析命令行参数。

    Returns:
        argparse.Namespace: 包含 session_id 等配置的参数对象。
    """
    parser = argparse.ArgumentParser(description="Mini Agent MVP CLI")
    parser.add_argument(
        "--session",
        default="default",
        help="Session ID used to keep conversation memory. Default: default",
    )
    parser.add_argument(
        "--show-trace",
        action="store_true",
        help="Print tool call traces after each turn.",
    )
    return parser.parse_args()


def create_runtime():
    """创建 AgentRuntime 及其依赖对象。

    main.py 只负责装配，不实现 Agent 主循环。
    """
    memory = JsonMemory("data")
    parser = LLMResponseParser()
    llm_client = LLMClient()
    tool_registry = ToolRegistry(memory=memory)
    max_steps = int(os.getenv("MAX_STEPS", "5"))

    return AgentRuntime(
        llm_client=llm_client,
        parser=parser,
        memory=memory,
        tool_registry=tool_registry,
        max_steps=max_steps,
    )


def run_cli():
    """启动命令行对话循环。

    这里不写 Agent 逻辑，只负责读取输入、调用 runtime、打印输出。
    """
    args = parse_args()
    runtime = create_runtime()

    print("Mini Agent Runtime started.")
    print(f"Session: {args.session}")
    print("Type exit / quit / q to stop.")
    print()

    while True:
        try:
            user_input = input("User: ").strip()
        except EOFError:
            print()
            print("Bye.")
            break

        if not user_input:
            continue
        if user_input.lower() in EXIT_COMMANDS:
            print("Bye.")
            break

        try:
            result = runtime.run_turn(args.session, user_input)
        except Exception as exc:
            # 最外层兜底，避免 CLI 因未知错误直接崩溃。
            print(f"Agent: 运行出错：{exc}")
            continue

        print(f"Agent: {result.get('answer', '')}")

        if result.get("error"):
            print(f"[error] {result['error']}")

        if args.show_trace and result.get("traces"):
            print("[trace]")
            print(json.dumps(result["traces"], ensure_ascii=False, indent=2))


def main():
    """程序主入口。

    捕获 KeyboardInterrupt，让 Ctrl+C 退出更友好。
    """
    try:
        run_cli()
    except KeyboardInterrupt:
        print()
        print("Bye.")
    except Exception as exc:
        print(f"启动失败：{exc}")


if __name__ == "__main__":
    main()
