"""
01 · Assistant vs Agent  —  the core difference, in code.

An ASSISTANT answers with words. It might guess, and it can be wrong.
An AGENT uses a TOOL to actually DO the work — so its answer is exact.

You'll ask an LLM to do a calculation two ways:
  (A) as an assistant  -> it replies in words (and may get it wrong)
  (B) as an agent      -> it calls a real calculator tool (always exact)

-------------------------------------------------------------------
YOUR TASKS
  TODO 1: Write the `task` question (a multi-step arithmetic problem).
  TODO 2: Implement the `calculator` tool so the agent can compute exactly.
Then run it and compare the two answers.
-------------------------------------------------------------------
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.llm_client import LLMClient


def calculator(expression: str):
    """
    A real tool: evaluates a math expression and returns the exact number.

    TODO 2: Implement this. Evaluate `expression` (e.g. "0.185*2480 + 365")
            and return the numeric result.
            Hint: eval(expression, {"__builtins__": {}}, {}) keeps it simple & safe-ish.
    """
    # Done (TODO 2): I walk the expression's syntax tree instead of calling eval(),
    # so only numbers and + - * / ( ) can run. Anything else becomes an error string.
    import ast, operator
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.USub: operator.neg}

    def walk(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return ops[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in ops:
            return ops[type(node.op)](walk(node.operand))
        raise ValueError("only numbers and + - * / are allowed")

    try:
        return round(walk(ast.parse(expression, mode="eval").body), 4)
    except (SyntaxError, ValueError, ZeroDivisionError) as e:
        return f"error: {e}"


def main():
    client = LLMClient()

    # TODO 1: Write a multi-step arithmetic task, e.g. an 18.5% share plus a fixed amount.
    # Done (TODO 1): a small trip-budget sum, the same kind of maths my capstone does.
    task = ("A Dubai trip costs 1240 AED for flights plus 3 hotel nights at 385 AED each. "
            "The hotel adds a 7.5% service fee on the room total. "
            "What is the total in AED? Give only the number.")

    if not task:
        print("Please complete TODO 1 (write the `task`).")
        return

    print("=" * 60)
    print(" (A) ASSISTANT — answers in words (may be wrong)")
    print("=" * 60)
    assistant_answer = client.get_completion(task, temperature=0.0)
    print(assistant_answer, "\n")

    print("=" * 60)
    print(" (B) AGENT — uses the calculator tool (exact)")
    print("=" * 60)
    # The 'agent' decides to use the calculator and passes it the expression.
    expression = "1240 + 3 * 385 * 1.075"   # flights + nights x rate x (1 + fee)  = 2481.625
    tool_result = calculator(expression)
    print(f"calculator({expression!r}) = {tool_result}\n")

    print("-" * 60)
    print("ANALYSIS: The assistant produced text; the agent RAN CODE.")
    print("Only the agent's answer is guaranteed correct — that's why agents use tools.")


if __name__ == "__main__":
    main()
