"""自研 Agent Runtime 主循环。

这个文件是项目核心，负责实现：
用户输入 -> LLM 决策 -> 工具调用 -> observation 回填 -> 最终回答。

注意：
    这里不依赖 LangChain / OpenHands 等现成 Agent 框架。
"""

import json

from agent.prompts import build_system_prompt


class AgentRuntime:
    """最小可用 Agent 的运行时。

    Args:
        llm_client: 负责调用真实 LLM API 的客户端。
        parser: 负责解析 LLM JSON 输出的解析器。
        memory: 负责读写 session、todo、trace 的存储对象。
        tool_registry: 负责按工具名执行工具的注册中心。
        max_steps: 单轮对话最多允许执行的推理/工具步骤数。

    Runtime 只负责“编排流程”，不负责具体实现细节：
    - LLM 怎么请求，由 llm_client 负责；
    - LLM 输出怎么解析，由 parser 负责；
    - session 怎么存储，由 memory 负责；
    - 工具怎么执行，由 tool_registry 负责。
    """

    def __init__(self, llm_client, parser, memory, tool_registry, max_steps=5):
        """初始化 AgentRuntime。

        Args:
            llm_client: 必须提供 chat(messages) 方法。
            parser: 必须提供 parse(text) 方法。
            memory: 必须提供 load_session/save_session/append_trace 方法。
            tool_registry: 必须提供 execute(tool_name, arguments) 方法。
            max_steps (int): 单轮最多循环次数。

        Raises:
            ValueError: max_steps 小于 1 时抛出。
        """
        if max_steps < 1:
            raise ValueError("max_steps must be greater than 0")

        self.llm_client = llm_client
        self.parser = parser
        self.memory = memory
        self.tool_registry = tool_registry
        self.max_steps = max_steps

    def run_turn(self, session_id, user_input):
        """执行一轮用户输入，并返回 Agent 最终回答。

        Args:
            session_id (str): 当前会话 ID。
            user_input (str): 用户本轮输入。

        Returns:
            dict: {"answer": "...", "traces": [...], "error": None | "..."}。

        主循环步骤：
            1. 加载 session；
            2. 保存用户消息；
            3. 构造 messages；
            4. 调用 LLM；
            5. 解析 JSON；
            6. final 直接返回；
            7. tool_call 执行工具；
            8. 工具结果作为 observation 放回 messages；
            9. 最多循环 max_steps 次。
        """
        traces = []

        try:
            session = self.memory.load_session(session_id)
            session = self._normalize_session(session_id, session)
        except Exception as exc:
            return self._error_response(f"加载 session 失败：{exc}", traces)

        try:
            session["messages"].append({"role": "user", "content": user_input})
            self.memory.save_session(session)
        except Exception as exc:
            return self._error_response(f"保存用户输入失败：{exc}", traces)

        messages = self._build_messages(session, user_input)

        for step in range(1, self.max_steps + 1):
            try:
                llm_text = self.llm_client.chat(messages)
            except Exception as exc:
                return self._error_response(f"调用 LLM 失败：{exc}", traces)

            try:
                parse_result = self.parser.parse(llm_text)
            except Exception as exc:
                observation = self._format_parser_error(str(exc))
                messages.append({"role": "user", "content": observation})
                continue

            if not getattr(parse_result, "ok", False):
                observation = self._format_parser_error(getattr(parse_result, "error", "未知解析错误"))
                messages.append({"role": "user", "content": observation})
                continue

            action = getattr(parse_result, "action", None) or {}
            action_type = action.get("type")

            if action_type == "final":
                answer = action.get("answer", "")
                try:
                    session["messages"].append({"role": "assistant", "content": answer})
                    self.memory.save_session(session)
                except Exception as exc:
                    return self._error_response(f"保存助手回答失败：{exc}", traces)

                return {"answer": answer, "traces": traces, "error": None}

            if action_type == "tool_call":
                tool_result = self._handle_tool_call(session_id, session, step, action)
                traces.append(tool_result["trace"])
                messages.append({"role": "user", "content": self._format_observation(tool_result)})
                continue

            observation = self._format_parser_error(f"未知 action type：{action_type}")
            messages.append({"role": "user", "content": observation})

        answer = f"已达到最大步数限制（{self.max_steps}），本轮暂时停止。"

        try:
            session["messages"].append({"role": "assistant", "content": answer})
            self.memory.save_session(session)
        except Exception:
            # 这里不继续抛出异常，避免“最大步数”场景因为保存失败导致程序崩溃。
            pass

        return {"answer": answer, "traces": traces, "error": "max_steps_exceeded"}

    def _build_messages(self, session, user_input):
        """构造发送给 LLM 的 messages。

        Args:
            session (dict): 当前 session 数据。
            user_input (str): 用户本轮输入。

        Returns:
            list[dict]: OpenAI 风格的 messages。

        说明：
            user_input 参数保留在签名里，是为了让调用处更直观。
            当前实现会从 session["messages"] 中读取最近历史，其中已经包含本轮输入。
        """
        state = session.get("state", {})
        history = session.get("messages", [])[-10:]

        messages = [
            {"role": "system", "content": build_system_prompt()},
            {
                "role": "system",
                "content": (
                    "Current session state:\n"
                    f"{json.dumps(state, ensure_ascii=False, indent=2)}\n\n"
                    "Use this state as cross-turn memory. "
                    "If the user refers to a previous task and last_task_id exists, "
                    "prefer using that task_id with the todo tool instead of treating "
                    "the request as a new unrelated task."
                ),
            },
        ]

        for item in history:
            role = item.get("role", "user")
            content = item.get("content", "")
            if role in {"system", "user", "assistant", "tool"}:
                messages.append({"role": role, "content": content})

        if not history and user_input:
            messages.append({"role": "user", "content": user_input})

        return messages

    def _handle_tool_call(self, session_id, session, step, action):
        """执行一次工具调用并记录结果。

        Args:
            session_id (str): 当前会话 ID。
            session (dict): 当前 session 数据。
            step (int): 当前步骤编号。
            action (dict): parser 解析出的 tool_call 动作。

        Returns:
            dict: 工具执行结果或错误信息。

        返回结构中包含：
            - result: 工具成功结果；
            - error: 错误信息；
            - trace: 本次工具调用 trace。
        """
        tool_name = action.get("tool_name")
        arguments = action.get("arguments") or {}
        result = None
        error = None

        try:
            if not tool_name:
                raise ValueError("tool_name 不能为空")
            if not isinstance(arguments, dict):
                raise ValueError("arguments 必须是 JSON object")

            result = self.tool_registry.execute(tool_name, arguments)
            if isinstance(result, dict) and result.get("error"):
                error = result["error"]
        except Exception as exc:
            error = str(exc)
            result = {"error": error}

        trace = {
            "step": step,
            "tool_name": tool_name,
            "arguments": arguments,
            "result": result if error is None else None,
            "error": error,
        }

        try:
            self.memory.append_trace(session_id, trace)
        except Exception as exc:
            trace["trace_error"] = f"记录 trace 失败：{exc}"

        self._update_session_state_after_tool(session, tool_name, arguments, result)

        try:
            self.memory.save_session(session)
        except Exception as exc:
            trace["session_save_error"] = f"保存 session state 失败：{exc}"

        return {"result": result, "error": error, "trace": trace}

    def _format_observation(self, tool_result):
        """把工具结果转成 LLM 可以继续阅读的 observation。

        Args:
            tool_result (dict): 工具返回值或错误信息。

        Returns:
            str: observation 文本。

        这里用 user role 追加给 LLM，是为了兼容最简单的 Chat Completions 调用。
        后续如果接入更严格的 tool role，可以再调整消息格式。
        """
        payload = {
            "type": "observation",
            "tool_result": tool_result.get("result"),
            "error": tool_result.get("error"),
        }
        return (
            "工具执行结果如下，请基于该结果继续下一步。"
            "你仍然必须只输出 JSON，type 只能是 final 或 tool_call。\n"
            f"{json.dumps(payload, ensure_ascii=False)}"
        )

    def _normalize_session(self, session_id, session):
        """确保 session 至少包含运行时需要的三个字段。"""
        if not isinstance(session, dict):
            session = {}

        session.setdefault("session_id", session_id)
        session.setdefault("messages", [])
        session.setdefault("state", {})

        if not isinstance(session["messages"], list):
            session["messages"] = []
        if not isinstance(session["state"], dict):
            session["state"] = {}

        return session

    def _update_session_state_after_tool(self, session, tool_name, arguments, result):
        """根据工具结果更新跨轮次状态。

        MVP 中最重要的状态是 last_task_id：
        todo create 成功后，下一轮用户说“刚才那个任务”时，LLM 可以使用它。
        """
        if tool_name != "todo" or not isinstance(result, dict):
            return

        action = arguments.get("action")
        task_id = result.get("task_id")

        if action == "create" and task_id:
            session.setdefault("state", {})
            session["state"]["last_task_id"] = task_id

    def _format_parser_error(self, error):
        """把解析错误反馈给 LLM，让它有机会在下一步修正输出。"""
        payload = {"type": "parser_error", "error": error}
        return (
            "你的上一条输出无法被解析。请修正后重新输出 JSON，"
            "不要输出 Markdown 或额外解释。\n"
            f"{json.dumps(payload, ensure_ascii=False)}"
        )

    def _error_response(self, message, traces):
        """构造统一错误返回，避免异常向 CLI 扩散。"""
        return {"answer": message, "traces": traces, "error": message}
