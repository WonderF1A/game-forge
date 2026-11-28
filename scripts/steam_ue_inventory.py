#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""steam_ue_inventory.py — 从 retoc manifest(pakstore.json) 生成可读资产清单。

用法：
  python steam_ue_inventory.py pakstore.json --game-prefix /Game --out inventory.json
"""
import argparse
import collections
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def walk_entries(store):
    oplog = store.get("oplog", store)
    return oplog.get("entries", [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("store")
    ap.add_argument("--game-prefix", default="/Game")
    ap.add_argument("--out", default="inventory.json")
    args = ap.parse_args()

    store = json.load(open(args.store, encoding="utf-8"))
    entries = walk_entries(store)

    rows = []
    for e in entries:
        pse = e.get("packagestoreentry", {})
        pkgs = e.get("packagedata", [])
        for p in pkgs:
            fn = p.get("filename", "")
            rows.append({
                "package": pse.get("packagename", ""),
                "file": fn,
                "id": p.get("id"),
                "bulk": [b.get("id") for b in e.get("bulkdata", [])],
            })

    game = [r for r in rows if r["package"].startswith(args.game_prefix)]

    def cls(path):
        p = path.lower()
        if "/characters/" in p or "/character/" in p: return "character"
        if "/environment/" in p or "/env/" in p or "/level" in p and "/levels/" not in p: return "environment"
        if "/ui/" in p or "/widget" in p or "/hud" in p: return "ui"
        if "/audio/" in p or "/sound" in p or "/music" in p or "/sfx" in p: return "audio"
        if "/vfx/" in p or "/niagara/" in p or "/fx/" in p: return "vfx"
        if "/levels/" in p or "maps/" in p: return "level"
        if "/materials/" in p or "/mat_" in p: return "material"
        if "/blueprint" in p or "/bp_" in p: return "blueprint"
        if "/data/" in p or "/datatable" in p or "/dt_" in p or "/curve" in p: return "data"
        if "/animation/" in p or "/anim_" in p: return "anim"
        if "/texture" in p or "/tex_" in p: return "texture"
        return "other"

    buckets = collections.defaultdict(list)
    for r in game:
        buckets[cls(r["package"])].append(r["package"])

    # 资产类名（去掉路径与 _C 后缀）统计，看系统构成
    kinds = collections.Counter()
    for r in game:
        name = r["package"].rsplit("/", 1)[-1]
        m = re.match(r"^(BP|DT|DA|SM|SK|M|MI|T|A|AC|AM|E|WBP|UI|NS|FX|S|SC|P|LS|LV|C|Curve|CV)_", name)
        kinds[m.group(1) if m else "?"] += 1

    out = {
        "source": os.path.abspath(args.store),
        "total_packages": len(rows),
        "game_packages": len(game),
        "by_class": {k: len(v) for k, v in sorted(buckets.items(), key=lambda kv: -len(kv[1]))},
        "by_prefix": kinds.most_common(30),
        "classes": {k: sorted(v) for k, v in buckets.items()},
    }
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("包总数 %d，本项目 %d" % (len(rows), len(game)))
    for k, v in out["by_class"].items():
        print("  %-12s %5d" % (k, v))
    print("前缀分布：", ", ".join("%s=%d" % kv for kv in out["by_prefix"][:14]))
    print("→ %s" % args.out)


if __name__ == "__main__":
    main()
