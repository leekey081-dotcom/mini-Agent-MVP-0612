"""LLM 输出解析器。

真实模型可能返回纯 JSON，也可能包在 ```json 代码块中。
这个模块负责尽量提取 JSON，并校验动作格式。
"""

import json
import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ParseResult:
    """解析结果对象。

    Attributes:
        ok (bool): 是否解析成功。
        action (dict | None): 成功时的动作，例如 final 或 tool_call。
        error (str | None): 失败时的错误说明。

    TODO:
        - 可以改成 dataclass，让结构更清晰。
    """
    ok: bool
    action: Optional[dict] = None
    error: Optional[str] = None


class LLMResponseParser:
    """解析并校验 LLM 返回文本。"""

    def parse(self, text):
        """解析 LLM 文本输出。

        Args:
            text (str): 模型返回的原始文本。

        Returns:
            ParseResult: 解析成功或失败的结构化结果。

        解析失败时不会抛异常，而是返回 ok=False 的 ParseResult。
        """
        if not isinstance(text, str) or not text.strip():
            return ParseResult(ok=False, error="LLM 输出为空或不是字符串")

        json_text = self._extract_json_text(text)
        if not json_text:
            return ParseResult(ok=False, error="未找到 JSON 内容")

        try:
            data = json.loads(json_text)
        except json.JSONDecodeError as exc:
            return ParseResult(ok=False, error=f"JSON 解析失败：{exc.msg}")

        return self._validate_action(data)

    def _extract_json_text(self, text):
        """从文本中提取 JSON 片段。

        Args:
            text (str): 模型原始输出。

        Returns:
            str: 可能是 JSON 的文本片段。

        支持三类常见输出：
            1. 纯 JSON；
            2. Markdown ```json 代码块；
            3. 前后有解释文字，中间包含 JSON。
        """
        stripped = text.strip()

        # 情况一：模型直接返回纯 JSON。
        if stripped.startswith("{") and stripped.endswith("}"):
            return stripped

        # 情况二：模型把 JSON 包在 Markdown 代码块中。
        code_block = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.DOTALL | re.IGNORECASE)
        if code_block:
            return code_block.group(1).strip()

        # 情况三：前后有少量解释文字。这里用括号计数找到第一个完整 JSON 对象。
        return self._find_first_json_object(stripped)

    def _validate_action(self, data):
        """校验解析后的动作结构。

        Args:
            data (dict): json.loads 得到的数据。

        Returns:
            ParseResult: 校验结果。

        合法动作只有两种：
            - {"type": "final", "answer": "..."}
            - {"type": "tool_call", "tool_name": "...", "arguments": {...}}
        """
        if not isinstance(data, dict):
            return ParseResult(ok=False, error="JSON 顶层必须是 object")

        action_type = data.get("type")
        if action_type == "final":
            answer = data.get("answer")
            if not isinstance(answer, str):
                return ParseResult(ok=False, error="final 动作必须包含字符串字段 answer")
            return ParseResult(ok=True, action={"type": "final", "answer": answer})

        if action_type == "tool_call":
            tool_name = data.get("tool_name")
            arguments = data.get("arguments", {})

            if not isinstance(tool_name, str) or not tool_name:
                return ParseResult(ok=False, error="tool_call 动作必须包含字符串字段 tool_name")
            if not isinstance(arguments, dict):
                return ParseResult(ok=False, error="tool_call 动作的 arguments 必须是 object")

            return ParseResult(
                ok=True,
                action={
                    "type": "tool_call",
                    "tool_name": tool_name,
                    "arguments": arguments,
                },
            )

        return ParseResult(ok=False, error="type 必须是 final 或 tool_call")

    def _find_first_json_object(self, text):
        """从混合文本中提取第一个完整 JSON object 字符串。

        这个方法只做轻量提取：找到第一个 ``{`` 后，用括号深度匹配到对应 ``}``。
        它不会理解字符串里的所有复杂转义，但足够覆盖 MVP 中 LLM 前后加解释的场景。
        """
        start = text.find("{")
        if start == -1:
            return ""

        depth = 0
        in_string = False
        escape = False

        for index in range(start, len(text)):
            char = text[index]

            if escape:
                escape = False
                continue

            if char == "\\" and in_string:
                escape = True
                continue

            if char == '"':
                in_string = not in_string
                continue

            if in_string:
                continue

            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return text[start : index + 1].strip()

        return ""
