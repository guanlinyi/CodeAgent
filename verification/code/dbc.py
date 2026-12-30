"""Independent raw bit oracle for classic CAN DBC integer signals."""

import re
from dataclasses import dataclass, field


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def key(name):
    return name.replace("_", "").lower()


@dataclass
class Signal:
    name: str
    bits: list[int]  # bit positions from least significant to most significant
    signed: bool
    selector: bool = False
    branch: int | None = None

    def boundaries(self):
        high = 1 << (len(self.bits) - self.signed)
        return (
            [-high, -1, 1, high - 1]
            if self.signed and high > 1
            else ([-1] if self.signed else [1, high - 1])
        )


@dataclass
class Message:
    name: str
    identifier: int
    size: int
    extended: bool
    signals: list[Signal] = field(default_factory=list)

    def branches(self):
        selectors = [s for s in self.signals if s.selector]
        values = sorted({s.branch for s in self.signals if s.branch is not None})
        check(
            len(selectors) == int(bool(values)), f"unresolved multiplexing: {self.name}"
        )
        if values:
            switch = selectors[0]
            check(
                not switch.signed and values[-1] < 1 << len(switch.bits),
                "invalid multiplexer",
            )
        for value in values or [None]:
            active = [s for s in self.signals if s.branch in (None, value)]
            bits = [bit for s in active for bit in s.bits]
            check(len(set(bits)) == len(bits), f"overlapping signals: {self.name}")
            yield value

    def vectors(self, masks=()):
        for branch in self.branches():
            zero = tuple(branch if s.selector else 0 for s in self.signals)
            values = {zero: None}
            final = list(zero)
            for i, signal in enumerate(self.signals):
                if signal.selector or signal.branch not in (None, branch):
                    continue
                for value in signal.boundaries():
                    values[zero[:i] + (value,) + zero[i + 1 :]] = None
                final[i] = -1 if signal.signed else signal.boundaries()[-1]
            values[tuple(final)] = None
            # Append new probes after the unchanged boundary rows of this branch.
            for i, signal in enumerate(self.signals):
                if signal.selector or signal.branch not in (None, branch):
                    continue
                span = 1 << len(signal.bits)
                for mask in masks:
                    value = mask % span
                    if signal.signed and value >= span // 2:
                        value -= span
                    values[zero[:i] + (value,) + zero[i + 1 :]] = None
            for row in values:
                word = 0
                for sig, raw in zip(self.signals, row):
                    for i, pos in enumerate(sig.bits):
                        word |= ((raw >> i) & 1) << pos
                yield row, list(word.to_bytes(8, "little"))


def load(path):
    messages = []
    ids, names = set(), set()
    for number, line in enumerate(path.read_bytes().decode("latin1").splitlines(), 1):
        tag = line.split(maxsplit=1)[:1]
        error = f"unsupported or invalid DBC at line {number}"
        if tag == ["BO_"]:
            m = re.fullmatch(r"\s*BO_\s+(\d+)\s+(\w+)\s*:\s*(\d+)\s+\S+\s*", line)
            check(m, error)
            raw, name, size = m.groups()
            raw, size = int(raw), int(size)
            ext = bool(raw & 0x80000000)
            ident = raw ^ (int(ext) << 31)
            check(0 < size <= 8 and ident < (1 << (29 if ext else 11)), error)
            check(raw not in ids and key(name) not in names, error)
            ids.add(raw)
            names.add(key(name))
            msg = Message(name, ident, size, ext)
            messages.append(msg)
            fields = set()
        elif tag == ["SG_"]:
            m = re.match(
                r"\s*SG_\s+(\w+)(?:\s+(M|m\d+))?\s*:\s*(\d+)\|(\d+)@([01])([+-])\s+\(",
                line,
            )
            check(messages and m, error)
            name, mux, start, width, order, sign = m.groups()
            p, width = int(start), int(width)
            check(1 <= width <= 64 and key(name) not in fields, error)
            fields.add(key(name))
            bits = []
            for _ in range(width):
                check(0 <= p < 8 * msg.size, error)
                bits.append(p)
                p += 1 if order == "1" else (-1 if p % 8 else 15)
            msg.signals.append(
                Signal(
                    name,
                    bits if order == "1" else bits[::-1],
                    sign == "-",
                    mux == "M",
                    int(mux[1:]) if mux and mux.startswith("m") else None,
                )
            )
        elif tag in (["SIG_VALTYPE_"], ["SG_MUL_VAL_"]) and len(line.split()) > 1:
            raise ValueError(error)
    check(messages and all(m.signals for m in messages), "missing messages or signals")
    for message in messages:
        list(message.branches())
    return messages
