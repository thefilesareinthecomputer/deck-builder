"""JSON Schema validation for brand.yaml, tokens.yaml and manifests. Every violation is reported."""
from __future__ import annotations

import json
from functools import cache
from importlib import resources
from typing import Any

from jsonschema import Draft202012Validator

NAMES = ("brand", "tokens", "manifest")


@cache
def load(name: str) -> dict[str, Any]:
    text = resources.files("deck_builder").joinpath("schemas", f"{name}.schema.json").read_text(encoding="utf-8")
    return dict(json.loads(text))


def errors(name: str, data: Any) -> list[str]:
    """Every violation as 'path: message', sorted for stable output."""
    validator = Draft202012Validator(load(name))
    out = []
    for e in validator.iter_errors(data):
        where = ".".join(str(p) for p in e.absolute_path) or "(top level)"
        out.append(f"{name}.yaml {where}: {e.message}")
    if name == "brand" and not out:
        from deck_builder.brand.layouts import SETS

        gen = data.get("generate", {})
        selected = gen.get("layout_set", "standard")
        for key in gen.get("layout_overrides", {}):
            if key not in SETS[selected]:
                out.append(f"brand.yaml generate.layout_overrides: {key!r} is outside the {selected} set. "
                           "Choose a layout from this set or change layout_set.")
    return sorted(out)
