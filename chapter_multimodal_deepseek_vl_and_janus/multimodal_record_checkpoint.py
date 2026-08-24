#!/usr/bin/env python3
"""Expose the canonical multimodal-record invariants."""

from pathlib import Path
from typing import Mapping, Sequence, cast

from multimodal_record_reference import build_report, load_case


fixture = Path(__file__).parent / "fixtures" / "multimodal_record_case.json"
report = build_report(load_case(fixture))
understanding = cast(Mapping[str, object], report["understanding"])
generation = cast(Mapping[str, object], report["generation"])

assert (understanding["visual_positions"], understanding["model_facing_positions"]) == (
    576,
    658,
)
assert (understanding["branch"], understanding["output_type"]) == (
    "understand",
    "text",
)
assert understanding["scoring_contract"] == "exact_count_after_normalization"
assert (generation["branch"], generation["output_type"]) == ("generate_ar", "image")
assert generation["scoring_contract"] == "shelf_prompt_rubric"
assert len(cast(Sequence[object], report["canonical_fields"])) == 8
assert report["output_objects_are_distinct"] is True


if __name__ == "__main__":
    print("canonical record: 8 fields")
    print(
        "understanding: model=fixture-v1; image=2bdd52fe...be2f; "
        "branch=understand; output=text; scorer=exact_count; positions=658"
    )
    print(
        "generation: model=fixture-v1; branch=generate_ar; "
        "output=image; scorer=shelf_prompt_rubric; distinct=True"
    )
