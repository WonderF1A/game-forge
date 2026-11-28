#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
game-forge · 任务账本（防循环 / 防重做）

数据：memory/ledger.json
命令：
  init
  query --key model:hero:retopo [--all] [--status done] [--fuzzy 0.82]
  add   --key ... --track T2 --title "..." [--artifact p] [--note s] [--parent id]
  done  --key ... [--artifact p] [--evidence p]
  fail  --key ... --note "原因" [--parent id]
  blocked --key ... --note "原因"
  link  --key ... --artifact p
  stats
  dump [--track T2] [--status failed]
  gc --days 30

退出码：0 正常；1 参数错；2 key 找不到。
"""
import argparse
import json
import os
import re
import sys

# Windows console default codepage is GBK; arrows/box glyphs crash it. Force UTF-8.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import time
from difflib import SequenceMatcher

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB = os.path.join(os.path.dirname(HERE), "memory", "ledger.json")

STATUSES = ("open", "done", "failed", "blocked", "superseded")


def norm_key(k):
    k = k.strip().lower()
    k = re.sub(r"[\s_]+", "-", k)
    k = re.sub(r"[^a-z0-9\-:\.]", "-", k)
    k = re.sub(r"-{2,}", "-", k)
    return k.strip("-:")


def load(db):
    if not os.path.exists(db):
        return {"schema": "game-forge/ledger/v1", "entries": {}, "seq": 0}
    with open(db, "r", encoding="utf-8") as f:
        return json.load(f)


def save(db, data):
    os.makedirs(os.path.dirname(os.path.abspath(db)), exist_ok=True)
    tmp = db + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, db)


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def find_exact(data, key):
    for eid, e in data["entries"].items():
        if e["key"] == key and e["status"] in ("open", "failed", "blocked", "done"):
            return eid, e
    return None, None


def find_fuzzy(data, key, threshold):
    hits = []
    for eid, e in data["entries"].items():
        r = SequenceMatcher(None, key, e["key"]).ratio()
        if r >= threshold:
            hits.append((r, eid, e))
    hits.sort(key=lambda x: -x[0])
    return hits


def upsert(data, key, track, title, status, artifact, evidence, note, parent):
    eid, e = find_exact(data, key)
    if e and e["status"] in ("failed", "blocked") and status == "open":
        # 重开：旧条目留档，新建条目继承 parent
        parent = parent or eid
        eid = None
    if eid:
        e = data["entries"][eid]
        e["status"] = status
        e["updated"] = now()
        if title:
            e["title"] = title
        if artifact:
            e["artifact"] = artifact
        if evidence:
            e["evidence"] = evidence
        if note:
            e["note"] = note
        if track:
            e["track"] = track
        return eid, e
    data["seq"] = data.get("seq", 0) + 1
    eid = "t%04d" % data["seq"]
    e = {"id": eid, "key": key, "track": track or "", "title": title or "",
         "status": status, "artifact": artifact or "", "evidence": evidence or "",
         "note": note or "", "parent": parent or "",
         "created": now(), "updated": now()}
    data["entries"][eid] = e
    return eid, e


def fmt(e):
    s = "  %-6s %-34s %-7s %s" % (e["id"], e["key"], e["status"], e.get("title", ""))
    if e.get("artifact"):
        s += "\n         artifact: %s" % e["artifact"]
    if e.get("note"):
        s += "\n         note: %s" % e["note"]
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("init")

    q = sub.add_parser("query")
    q.add_argument("--key", required=True)
    q.add_argument("--all", action="store_true", help="前缀匹配整条赛道")
    q.add_argument("--status")
    q.add_argument("--fuzzy", type=float, default=0.82)

    for name in ("add", "done", "fail", "blocked", "link"):
        p = sub.add_parser(name)
        p.add_argument("--key", required=True)
        p.add_argument("--track", default="")
        p.add_argument("--title", default="")
        p.add_argument("--artifact", default="")
        p.add_argument("--evidence", default="")
        p.add_argument("--note", default="")
        p.add_argument("--parent", default="")

    st = sub.add_parser("stats")
    st.add_argument("--track")

    d = sub.add_parser("dump")
    d.add_argument("--track")
    d.add_argument("--status")

    g = sub.add_parser("gc")
    g.add_argument("--days", type=int, default=30)

    args = ap.parse_args()
    if not args.cmd:
        ap.print_help()
        return 1

    data = load(args.db)

    if args.cmd == "init":
        save(args.db, data)
        print("ledger 就绪：%s（%d 条）" % (args.db, len(data["entries"])))
        return 0

    if args.cmd == "query":
        key = norm_key(args.key)
        eid, e = find_exact(data, key)
        rows = []
        if e:
            rows.append(e)
        if args.all:
            rows += [x for x in data["entries"].values()
                     if x["key"].startswith(key) and (not e or x["id"] != e["id"])]
        fuzzy = find_fuzzy(data, key, args.fuzzy)
        fuzzy = [(r, x) for r, i, x in fuzzy
                 if not e or x["id"] != e["id"]]
        if args.status:
            rows = [x for x in rows if x["status"] == args.status]
        if rows:
            print("命中 %d 条：" % len(rows))
            for x in rows:
                print(fmt(x))
        if fuzzy:
            print("\n近似 %d 条（可能是同一件事，别重做）：" % len(fuzzy))
            for r, x in fuzzy[:6]:
                print("  %.2f %s" % (r, fmt(x).strip()))
        if not rows and not fuzzy:
            print("未做过：%s —— 可以开工。" % key)
            print("提示：开工后用 `add --key %s --track T? --title ...` 登记。" % key)
        # 防循环提示
        fails = [x for x in data["entries"].values()
                 if x["key"] == key and x["status"] == "failed"]
        if len(fails) >= 3:
            print("\n⚠ 该 key 已失败 %d 次 → 按 references/60-ledger.md 判为循环，"
                  "应换方案或上报主人，不许再试原方法。" % len(fails))
        return 0

    if args.cmd in ("add", "done", "fail", "blocked", "link"):
        key = norm_key(args.key)
        status = {"add": "open", "done": "done", "fail": "failed",
                  "blocked": "blocked", "link": "open"}[args.cmd]
        if args.cmd == "fail" and not args.note:
            print("fail 必须给 --note 写失败原因（这是给下一次的你用的）", file=sys.stderr)
            return 1
        eid, e = upsert(data, key, args.track, args.title, status,
                        args.artifact, args.evidence, args.note, args.parent)
        save(args.db, data)
        print("%s → %s %s [%s]" % (args.cmd, eid, key, e["status"]))
        return 0

    if args.cmd == "stats":
        counts = {}
        for x in data["entries"].values():
            if args.track and x.get("track") != args.track:
                continue
            counts[x["status"]] = counts.get(x["status"], 0) + 1
        print("账本 %s" % args.db)
        for s in STATUSES:
            if counts.get(s):
                print("  %-10s %d" % (s, counts[s]))
        if not counts:
            print("  （空）")
        tracks = {}
        for x in data["entries"].values():
            tracks[x.get("track") or "?"] = tracks.get(x.get("track") or "?", 0) + 1
        if tracks:
            print("  按赛道：" + " · ".join("%s=%d" % kv for kv in sorted(tracks.items())))
        return 0

    if args.cmd == "dump":
        rows = list(data["entries"].values())
        if args.track:
            rows = [x for x in rows if x.get("track") == args.track]
        if args.status:
            rows = [x for x in rows if x["status"] == args.status]
        rows.sort(key=lambda x: (x.get("track", ""), x["key"]))
        for x in rows:
            print(fmt(x))
        print("\n共 %d 条" % len(rows))
        return 0

    if args.cmd == "gc":
        cutoff = time.time() - args.days * 86400
        n = 0
        for x in data["entries"].values():
            if x["status"] in ("done", "superseded"):
                try:
                    t = time.mktime(time.strptime(x["updated"], "%Y-%m-%dT%H:%M:%S"))
                except Exception:
                    continue
                if t < cutoff:
                    x["status"] = "superseded"
                    x["note"] = (x.get("note", "") + " [gc %s]" % now()).strip()
                    n += 1
        save(args.db, data)
        print("归档 %d 条（> %d 天）" % (n, args.days))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
