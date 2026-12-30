"""A constrained Chinese task language. Never guess omitted acceptance criteria."""

import json
import re

NAME = r"[A-Za-z_]\w*"
NUMBER = r"(-?[0-9]+)"


def interpret(goal, contract=None):
    text = re.sub(r"[，,。；;：\s]+", " ", goal).strip()
    if re.fullmatch(r"(?:请|请帮我)? *(检查|验证) *CAN *报文", text, re.I):
        if contract:
            raise ValueError("CAN verification takes the project DBC as its contract")
        return "bench", {}
    match = re.fullmatch(
        rf"(?:请|请帮我)? *(修复|检查|验证|新增|实现) *(?:函数 *)?({NAME}(?:::{NAME})?)(?: +(.*))?",
        text,
    )
    if not match:
        raise ValueError("unsupported goal")
    verb, name, rule = match.groups()
    action = {
        "修复": "repair",
        "检查": "check",
        "验证": "check",
        "新增": "compose",
        "实现": "compose",
    }[verb]
    if contract:
        spec = json.loads(contract.read_text())
        if action == "compose" or rule or spec["function"] != name:
            raise ValueError("goal conflicts with contract")
        return action, spec
    if not rule or "::" in name:
        raise ValueError("provide a complete integer rule or an interface contract")
    parts = re.fullmatch(
        rf"输入(?:范围)? *(?:为|从)? *{NUMBER} *(?:到|至) *{NUMBER} +"
        rf"(低于|小于|不超过) *{NUMBER} *(?:时 *)?返回 *{NUMBER} +"
        rf"(达到|不低于|高于|超过) *{NUMBER} *(?:时 *)?返回 *{NUMBER} +"
        rf"(?:其余|否则|其他情况) *返回 *{NUMBER}",
        rule,
    )
    if not parts:
        raise ValueError("incomplete or ambiguous bands")
    lo, hi, left, a, low, right, b, high, middle = parts.groups()
    lo, hi, a, b = map(int, (lo, hi, a, b))
    if not (-(2**31) < lo < a < b < hi < 2**31 and hi - lo <= 4095):
        raise ValueError("require ordered bounds and at most 4096 input values")
    cuts = [
        dict(at=a, inclusive=left != "不超过"),
        dict(at=b, inclusive=right in ("达到", "不低于")),
    ]
    if a + int(not cuts[0]["inclusive"]) >= b + int(not cuts[1]["inclusive"]):
        raise ValueError("empty middle band")
    levels = list(map(int, (low, middle, high)))
    if any(not -(2**31) <= n < 2**31 for n in levels):
        raise ValueError("outputs must fit int32")
    return action, dict(
        function=name,
        range=[lo, hi],
        cuts=cuts,
        levels=levels,
        tags=["range"],
        observe="$return",
    )
