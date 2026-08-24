#!/usr/bin/env python3
"""Dependency-free Engram suffix, multi-head lookup, and collision reference."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any, Sequence


@dataclass(frozen=True)
class Address:
    head: str
    table: str
    row: int


@dataclass(frozen=True)
class LookupRecord:
    record_id: str
    canonical_suffix: tuple[int, ...]
    addresses: tuple[Address, ...]
    retrieved_value: tuple[float, ...]
    gate: float
    residual_update: tuple[float, ...]

    def as_report_row(self) -> dict[str, Any]:
        """Return the stable JSON-facing schema for one lookup record."""

        return {
            "record_id": self.record_id,
            "canonical_suffix": self.canonical_suffix,
            "addresses": tuple(
                {"head": address.head, "table": address.table, "row": address.row}
                for address in self.addresses
            ),
            "retrieved_value": self.retrieved_value,
            "gate": self.gate,
            "residual_update": self.residual_update,
        }


def fixed_suffix(
    canonical_tokens: Sequence[int], target_position: int, order: int, pad_id: int
) -> tuple[int, ...]:
    tokens = tuple(int(token) for token in canonical_tokens)
    if not tokens:
        raise ValueError("canonical_tokens must not be empty")
    if target_position < 0 or target_position >= len(tokens):
        raise ValueError("target_position is outside canonical_tokens")
    if order <= 0:
        raise ValueError("order must be positive")
    start = target_position - order + 1
    prefix = (int(pad_id),) * max(0, -start)
    visible = tokens[max(0, start) : target_position + 1]
    suffix = prefix + visible
    if len(suffix) != order:
        raise AssertionError("fixed suffix width was not preserved")
    return suffix


def hash_address(suffix: Sequence[int], head: dict[str, Any]) -> Address:
    multipliers = tuple(int(value) for value in head["multipliers"])
    if len(multipliers) != len(suffix):
        raise ValueError("each hash head needs one multiplier per suffix token")
    modulus = int(head["modulus"])
    if modulus <= 0:
        raise ValueError("hash modulus must be positive")
    row = (
        sum(
            multiplier * int(token)
            for multiplier, token in zip(multipliers, suffix, strict=True)
        )
        % modulus
    )
    return Address(head=str(head["name"]), table=str(head["table"]), row=row)


def _lookup_rows(
    addresses: Sequence[Address], tables: dict[str, Any]
) -> tuple[float, ...]:
    retrieved: list[tuple[float, ...]] = []
    for address in addresses:
        rows = tables.get(address.table)
        if not isinstance(rows, dict) or str(address.row) not in rows:
            raise ValueError(f"missing row {address.table}:{address.row}")
        vector = tuple(float(value) for value in rows[str(address.row)])
        if not vector or any(not math.isfinite(value) for value in vector):
            raise ValueError("table rows must be nonempty finite vectors")
        retrieved.append(vector)
    width = len(retrieved[0])
    if any(len(vector) != width for vector in retrieved):
        raise ValueError("all retrieved rows must have equal width")
    return tuple(
        math.fsum(vector[column] for vector in retrieved) for column in range(width)
    )


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exp_value = math.exp(value)
    return exp_value / (1.0 + exp_value)


def build_lookup_record(
    record: dict[str, Any],
    *,
    order: int,
    pad_id: int,
    heads: Sequence[dict[str, Any]],
    tables: dict[str, Any],
    gate_weights: Sequence[float],
    gate_bias: float,
) -> LookupRecord:
    suffix = fixed_suffix(
        record["canonical_tokens"], int(record["target_position"]), order, pad_id
    )
    addresses = tuple(hash_address(suffix, head) for head in heads)
    if len({(address.head, address.table) for address in addresses}) != len(addresses):
        raise ValueError("hash head/table identities must be unique")
    retrieved = _lookup_rows(addresses, tables)
    hidden = tuple(float(value) for value in record["hidden_state"])
    weights = tuple(float(value) for value in gate_weights)
    if len(hidden) != len(weights) or not hidden:
        raise ValueError("hidden state and gate weights must have equal positive width")
    gate_logit = math.fsum(
        value * weight for value, weight in zip(hidden, weights, strict=True)
    ) + float(gate_bias)
    if not math.isfinite(gate_logit):
        raise ValueError("gate logit must be finite")
    gate = _sigmoid(gate_logit)
    return LookupRecord(
        record_id=str(record["record_id"]),
        canonical_suffix=suffix,
        addresses=addresses,
        retrieved_value=retrieved,
        gate=gate,
        residual_update=tuple(gate * value for value in retrieved),
    )


def find_collisions(records: Sequence[LookupRecord]) -> tuple[dict[str, Any], ...]:
    buckets: dict[tuple[str, str, int], list[str]] = {}
    for record in records:
        for address in record.addresses:
            buckets.setdefault((address.head, address.table, address.row), []).append(
                record.record_id
            )
    return tuple(
        {
            "head": head,
            "table": table,
            "row": row,
            "record_ids": tuple(record_ids),
        }
        for (head, table, row), record_ids in sorted(buckets.items())
        if len(record_ids) > 1
    )


def build_report(case: dict[str, Any]) -> dict[str, Any]:
    records = tuple(
        build_lookup_record(
            record,
            order=int(case["order"]),
            pad_id=int(case["pad_id"]),
            heads=case["heads"],
            tables=case["tables"],
            gate_weights=case["gate_weights"],
            gate_bias=float(case["gate_bias"]),
        )
        for record in case["records"]
    )
    return {
        "records": [record.as_report_row() for record in records],
        "collisions": list(find_collisions(records)),
        "interpretation_limit": "fixture lookup and gate, not a trained Engram layer",
    }


def load_case(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Engram fixture must contain an object")
    return value


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "engram_lookup_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
