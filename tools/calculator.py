"""计算器工具。

输入示例：
    {"expression": "12 * 3 + 5"}

输出示例：
    {"result": 41}
"""

import ast
import operator
import re

from tools.base import BaseTool


class CalculatorTool(BaseTool):
    """安全的四则运算工具。

    这里不直接使用无限制 eval，而是先做字符白名单检查，
    再用 ast 解析并只允许有限的数学节点。
    """

    name = "calculator"
    description = "计算简单四则运算表达式，例如 1 + 2 * 3。"

    _OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    def run(self, arguments):
        """执行计算。

        Args:
            arguments (dict): 包含 expression 的参数字典。

        Returns:
            dict: 计算结果或错误信息。
        """
        if not isinstance(arguments, dict):
            return {"error": "arguments must be a dict"}

        expression = arguments.get("expression")
        if expression is None:
            return {"error": "missing expression"}
        if not isinstance(expression, str) or not expression.strip():
            return {"error": "expression must be a non-empty string"}
        if not self._is_safe_expression(expression):
            return {"error": "expression contains unsupported characters"}

        try:
            tree = ast.parse(expression, mode="eval")
            result = self._eval_node(tree.body)
        except ZeroDivisionError:
            return {"error": "division by zero"}
        except Exception as exc:
            return {"error": f"invalid expression: {exc}"}

        return {"result": result}

    def _is_safe_expression(self, expression):
        """检查表达式是否只包含允许字符。

        Args:
            expression (str): 用户要计算的表达式。

        Returns:
            bool: 表达式是否安全。
        """
        return re.fullmatch(r"[0-9+\-*/().\s]+", expression) is not None

    def _eval_node(self, node):
        """递归计算 ast 节点，只允许数字和基础运算符。"""
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.Num):
            return node.n
        if isinstance(node, ast.BinOp) and type(node.op) in self._OPERATORS:
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            return self._OPERATORS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in self._OPERATORS:
            value = self._eval_node(node.operand)
            return self._OPERATORS[type(node.op)](value)

        raise ValueError("unsupported expression")


def calculator(arguments):
    """函数式工具入口。

    Args:
        arguments (dict): 工具参数。

    Returns:
        dict: 工具结果。
    """
    return CalculatorTool().run(arguments)
