"""Safe deterministic calculator tool for NeuroRoute."""

import ast
import operator
import re

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_calculate(expression):
    """Evaluate basic arithmetic without executing arbitrary Python."""
    if len(expression) > 120:
        raise ValueError("Expression is too long.")

    tree = ast.parse(expression, mode="eval")

    def calculate(node):
        if isinstance(node, ast.Expression):
            return calculate(node.body)

        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value

        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            left = calculate(node.left)
            right = calculate(node.right)

            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("Exponent is too large.")

            result = _OPERATORS[type(node.op)](left, right)
            if abs(result) > 1e100:
                raise ValueError("Result is too large.")
            return result

        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](calculate(node.operand))

        raise ValueError("Unsupported arithmetic expression.")

    return calculate(tree)


def execute_calculation(prompt):
    """Extract a simple average or arithmetic expression."""
    lower = prompt.lower()

    if "average" in lower or "mean" in lower:
        values = re.findall(r"\d+(?:\.\d+)?", prompt)
        if not values:
            raise ValueError("No numeric values found.")

        numbers = [float(value) for value in values]
        expression = (
            "(" + " + ".join(map(str, numbers)) + ") / " + str(len(numbers))
        )
    else:
        match = re.search(r"[-+]?\d+(?:\.\d+)?(?:\s*[-+*/^]\s*[-+]?\d+(?:\.\d+)?)*", prompt)
        if not match:
            raise ValueError("Could not extract a supported calculation.")

        expression = match.group(0).replace("^", "**")

    result = safe_calculate(expression)

    return {
        "tool": "calculator",
        "expression": expression,
        "result": result,
        "success": True,
    }
