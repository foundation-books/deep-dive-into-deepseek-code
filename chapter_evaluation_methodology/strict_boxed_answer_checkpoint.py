from re import findall, fullmatch


def extract_one_boxed_integer(text: str) -> tuple[str, int | None]:
    boxes = findall(r"\\boxed\{([^{}]*)\}", text)
    if not boxes:
        return "invalid:no-box", None
    if len(boxes) != 1:
        return "invalid:multiple-boxes", None
    payload = boxes[0].strip()
    if fullmatch(r"[+-]?\d+", payload) is None:
        return "invalid:non-integer", None
    return "ok", int(payload)


assert extract_one_boxed_integer(r"Final: \boxed{32}") == ("ok", 32)
multiple_boxes = r"Reasoning: \boxed{17}; final: \boxed{32}"
assert extract_one_boxed_integer(multiple_boxes) == (
    "invalid:multiple-boxes",
    None,
)
assert extract_one_boxed_integer(r"Final: \boxed{1+2}") == (
    "invalid:non-integer",
    None,
)

if __name__ == "__main__":
    print(
        "parser outcomes:",
        extract_one_boxed_integer(r"Final: \boxed{32}"),
        extract_one_boxed_integer(multiple_boxes),
        extract_one_boxed_integer(r"Final: \boxed{1+2}"),
    )
