"""Starter scaffold for TileKernels-style MoE route-map exercises."""

__all__ = ["aligned_segment_size", "build_route_maps", "reduce_to_token_order"]


def aligned_segment_size(valid_routes: int, alignment: int) -> int:
    """Return the padded expert-segment size."""

    raise NotImplementedError("round a nonempty segment up to alignment")


def build_route_maps(topk_idx: list[list[int]], num_experts: int) -> dict[str, object]:
    """Build reversible token-slot and fused-position maps."""

    raise NotImplementedError("preserve token, route slot, and expert identity")


def reduce_to_token_order(
    expert_rows: list[list[float]],
    token_slot_to_pos: list[list[int]],
    route_weights: list[list[float]],
) -> list[list[float]]:
    """Return weighted expert-major rows to origin-token order."""

    raise NotImplementedError("skip invalid slots and accumulate in route order")
