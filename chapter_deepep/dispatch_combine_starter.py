"""Starter scaffold for the DeepEP dispatch/combine semantic exercise."""

__all__ = ["build_dispatch_records", "combine_route_outputs"]


def build_dispatch_records(
    token_rows: list[list[float]], routes: list[dict[str, object]]
) -> list[dict[str, object]]:
    """Deduplicate payload copies by token/destination while retaining routes."""

    _ = token_rows, routes
    raise NotImplementedError("preserve every route slot and one copy per rank")


def combine_route_outputs(
    route_outputs: list[dict[str, object]], num_tokens: int
) -> list[list[float]]:
    """Weight every route once and restore token-major order."""

    _ = route_outputs, num_tokens
    raise NotImplementedError("reject duplicates and missing route contributions")
