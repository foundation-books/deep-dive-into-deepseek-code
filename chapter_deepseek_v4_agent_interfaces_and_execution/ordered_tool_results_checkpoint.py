#!/usr/bin/env python3
"""Trace ordered tool-result commitment in the chapter's repair example."""

CallOutcome = tuple[str, str]
Trace = tuple[CallOutcome, ...]
CALL_ORDER = ("read", "search")
REVERSE_COMPLETION = (("search", "found"), ("read", "contents"))


def ordered_commit_trace(call_order: tuple[str, ...], completions: Trace) -> Trace:
    """Return durable outcomes in assistant call order."""
    outcomes = dict(completions)
    if set(outcomes) != set(call_order):
        raise ValueError("completions must match unique planned calls")
    return tuple((name, outcomes[name]) for name in call_order)


READ_RESULTS = ordered_commit_trace(CALL_ORDER, REVERSE_COMPLETION)
SUCCESS_TRACE = READ_RESULTS + (("edit", "applied"), ("test", "passed"))
DENIED_TRACE = READ_RESULTS + (("edit", "denied"),)
NO_SANDBOX_TRACE = READ_RESULTS + (("edit", "sandbox-unavailable"),)
assert tuple(name for name, _ in READ_RESULTS) == CALL_ORDER
assert SUCCESS_TRACE[-1] == ("test", "passed")
