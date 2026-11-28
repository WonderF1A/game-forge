#!/usr/bin/env python3
"""steam_ue_params.py — turn `uadump` JSON output into a readable parameter sheet.

The uadump tool (tools/uadump, built against the patched CUE4Parse checkout) writes one
JSON per asset with each export's own CUE4Parse JSON document embedded as a string.
This script flattens the interesting parts — material-instance parameters, subsurface
profiles, curve assets, sound-wave format headers — into two artefacts:

  <out>.json   machine-readable index keyed by asset name
  <out>.md     human/agent-readable table, ready to paste into a recipe doc

Usage:
  python steam_ue_params.py lookdev.json uds.json --out params_lookdev --title "MetaHuman lookdev"

Nothing here reads or redistributes the game's payload; only numbers, names and formats.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def load_export(record: dict[str, Any]) -> dict[str, Any] | None:
    """Return the first export that carries a parsed JSON body."""
    exports = record.get("exports") or []
    if not exports:
        return None
    raw = exports[0].get("json")
    if not isinstance(raw, str):
        return raw if isinstance(raw, dict) else None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def vec(value: Any) -> str:
    if isinstance(value, dict):
        hexv = value.get("Hex")
        r, g, b = value.get("R"), value.get("G"), value.get("B")
        a = value.get("A")
        parts = ",".join(f"{v:.4g}" if isinstance(v, (int, float)) else "?" for v in (r, g, b))
        tail = f" a={a:.4g}" if isinstance(a, (int, float)) and a != 1 else ""
        return f"({parts}{tail})" + (f" #{hexv}" if hexv else "")
    return str(value)


def flatten(value: Any, prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    if isinstance(value, dict):
        for k, v in value.items():
            key = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict) and "R" in v and "G" in v:
                out[key] = vec(v)
            elif isinstance(v, dict):
                out.update(flatten(v, key))
            elif isinstance(v, list):
                out[key] = f"[{len(v)} items]"
            else:
                out[key] = f"{v:.6g}" if isinstance(v, float) else str(v)
    return out


def mi_params(doc: dict[str, Any]) -> dict[str, Any]:
    props = doc.get("Properties") or {}
    scalars: dict[str, float] = {}
    for entry in props.get("ScalarParameterValues") or []:
        info = entry.get("ParameterInfo") or {}
        name = info.get("Name")
        val = entry.get("ParameterValue")
        if name is not None and isinstance(val, (int, float)):
            scalars[name] = round(float(val), 6)
    vectors: dict[str, str] = {}
    for entry in props.get("VectorParameterValues") or []:
        info = entry.get("ParameterInfo") or {}
        name = info.get("Name")
        val = entry.get("ParameterValue")
        if name:
            vectors[name] = vec(val)
    textures: dict[str, str] = {}
    for entry in props.get("TextureParameterValues") or []:
        info = entry.get("ParameterInfo") or {}
        name = info.get("Name")
        val = entry.get("ParameterValue") or {}
        if name:
            textures[name] = str(val.get("ObjectName", "")).replace("Texture2D'", "").rstrip("'")
    overrides = props.get("BasePropertyOverrides") or {}
    parent = props.get("Parent") or {}
    return {
        "parent": str(parent.get("ObjectName", "")).replace("Material'", "").rstrip("'"),
        "scalars": scalars,
        "vectors": vectors,
        "textures": textures,
        "overrides": {k: v for k, v in overrides.items() if not k.startswith("b")} | {
            k: v for k, v in overrides.items() if k.startswith("b")
        },
    }


def sound_header(doc: dict[str, Any]) -> dict[str, Any]:
    props = doc.get("Properties") or {}
    running = doc.get("RunningPlatformData") or {}
    return {
        "channels": props.get("NumChannels"),
        "sample_rate": props.get("SampleRate"),
        "duration_s": round(float(props.get("Duration") or 0), 3),
        "format": running.get("AudioFormat"),
        "chunks": running.get("NumChunks"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dump", nargs="+", help="uadump output JSON file(s)")
    ap.add_argument("--out", required=True, help="output basename (no extension)")
    ap.add_argument("--title", default="UE5 parameter sheet")
    args = ap.parse_args()

    index: dict[str, Any] = {}
    for path in args.dump:
        with open(path, encoding="utf-8") as fh:
            records = json.load(fh)
        for record in records:
            if not record.get("ok"):
                continue
            doc = load_export(record)
            if not doc:
                continue
            kind = doc.get("Type", "?")
            name = doc.get("Name") or os.path.splitext(os.path.basename(record["file"]))[0]
            if kind == "MaterialInstanceConstant":
                entry = {"kind": "material_instance", **mi_params(doc)}
            elif kind == "SubsurfaceProfile":
                entry = {
                    "kind": "subsurface_profile",
                    "settings": flatten((doc.get("Properties") or {}).get("Settings") or {}),
                }
            elif kind == "SoundWave":
                entry = {"kind": "sound_wave", **sound_header(doc)}
            elif kind in {"CurveFloat", "CurveLinearColor"}:
                props = doc.get("Properties") or {}
                keys = props.get("FloatCurve", {}).get("Keys") or props.get("ColorCurves") or []
                entry = {"kind": "curve", "points": len(keys) if isinstance(keys, list) else "?"}
            else:
                entry = {"kind": "other", "props": flatten((doc.get("Properties") or {}))}
            index[f"{name} ({kind})"] = entry

    base = os.path.abspath(args.out)
    with open(base + ".json", "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, indent=1)

    lines = [f"# {args.title}", "", f"来源：{', '.join(os.path.basename(p) for p in args.dump)}", ""]
    groups = [
        ("材质实例 · MaterialInstanceConstant", "material_instance"),
        ("次表面散射 · SubsurfaceProfile", "subsurface_profile"),
        ("声音 · SoundWave", "sound_wave"),
    ]
    for heading, kind in groups:
        rows = {k: v for k, v in index.items() if v.get("kind") == kind}
        if not rows:
            continue
        lines += [f"## {heading}", ""]
        for asset, data in sorted(rows.items()):
            lines.append(f"### {asset}")
            if kind == "material_instance":
                lines.append(f"- 父材质：`{data['parent']}`")
                for k, v in data["overrides"].items():
                    lines.append(f"- {k}：{v}")
                if data["scalars"]:
                    lines.append("- 标量参数：" + "、".join(f"`{k}`={v}" for k, v in data["scalars"].items()))
                if data["vectors"]:
                    lines.append("- 向量参数：" + "、".join(f"`{k}`={v}" for k, v in data["vectors"].items()))
                if data["textures"]:
                    lines.append("- 贴图参数：" + "、".join(f"`{k}`→{v}" for k, v in data["textures"].items()))
            elif kind == "subsurface_profile":
                lines.append("- " + " ｜ ".join(f"{k}={v}" for k, v in data["settings"].items()))
            else:
                lines.append("- " + " ｜ ".join(f"{k}={v}" for k, v in data.items() if k != "kind"))
            lines.append("")
    with open(base + ".md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    print(f"{len(index)} assets -> {base}.json / {base}.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
