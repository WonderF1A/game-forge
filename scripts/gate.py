#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
game-forge · 3A 门禁计算（gate）

输入：十二维分数 + 27 条红线判定 + 硬门禁命中项
输出：总分、判定、返工建议、必要时给主人的询问话术

用法：
  python gate.py --scores "D1=13,D2=10,D3=11,D4=7,D5=6,D6=7,D7=7,D8=6,D9=8,D10=5,D11=4,D12=3"
  python gate.py --scores scores.json --gates "check_frame_fail" --defects "P07,P19"
  python gate.py --scores scores.json --defect-table review/defects.md
  python gate.py --scores scores.json --defects "none" --json out.json
  python gate.py --list            # 评分卡维度 / 27 条红线 / 门禁 / 返工策略

scores.json 形如：{"D1": 13, ...} 或 {"dims": {...}, "gates": [...], "defects": ["P07"]}
--defects 取值：`none` 或 `all-pass` 表示全清；否则逗号分隔的 P01..P27（也可写 EXEMPT:P07 表示例外）
--defect-table 会检查该文件是否含全部 27 条判定行（缺则判 missing_defect_table）

退出码：0 通过（≥98 且红线全清且无门禁）；3 未通过（需自返工/问主人）；2 用法错。
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCORECARD = os.path.join(os.path.dirname(HERE), "assets", "scorecard.json")

# Windows 控制台默认 GBK，遇到 ✗ ▲ → 会 UnicodeEncodeError；统一走 UTF-8
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def load_card():
    with open(SCORECARD, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_scores(s):
    if os.path.isfile(s):
        with open(s, "r", encoding="utf-8") as f:
            j = json.load(f)
        dims = j.get("dims", j)
        gates = j.get("gates", [])
        defects = j.get("defects", [])
        out = {}
        for k, v in dims.items():
            if isinstance(k, str) and k.upper().startswith("D"):
                out[k.upper()] = float(v)
        return out, gates, defects
    out = {}
    for part in s.replace(";", ",").split(","):
        part = part.strip()
        if not part or "=" not in part:
            continue
        k, v = part.split("=", 1)
        out[k.strip().upper()] = float(v.strip())
    return out, [], []


def parse_defects(s):
    """返回 (hits, exempts, clean_declared)"""
    s = (s or "").strip()
    if not s:
        return [], [], False
    if s.lower() in ("none", "all-pass", "clean", "0"):
        return [], [], True
    hits, exempts = [], []
    for tok in re.split(r"[,;\s]+", s):
        tok = tok.strip()
        if not tok:
            continue
        if tok.upper().startswith("EXEMPT:"):
            exempts.append(tok.split(":", 1)[1].upper())
        else:
            hits.append(tok.upper())
    return hits, exempts, False


def check_defect_table(path):
    """检查红线判定表是否 27 行齐全，返回缺失的 id 列表"""
    try:
        txt = open(path, "r", encoding="utf-8", errors="replace").read()
    except OSError:
        return ["__unreadable__"]
    missing = []
    for i in range(1, 28):
        pid = "P%02d" % i
        if pid not in txt:
            missing.append(pid)
    return missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", default=None)
    ap.add_argument("--gates", default="")
    ap.add_argument("--defects", default=None, help="HIT 的红线，如 P07,P19；none=全清")
    ap.add_argument("--defect-table", default=None, help="27 行判定表文件，缺行判 missing_defect_table")
    ap.add_argument("--json", default=None)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    card = load_card()
    defects_card = card.get("defects", [])
    dmap = {d["id"]: d for d in defects_card}

    if args.list:
        print("评分卡 v%s（满分 %d，通过线 %d）\n" % (card["version"], card["scale"], card["pass_threshold"]))
        for d in card["dimensions"]:
            print("  %-4s %-12s %2d   %s" % (d["id"], d["name"], d["weight"], "/".join(d["checks"][:4])))
        print("\n27 条红线（任一 HIT 即不通过，%d 分/条）：" % abs(defects_card[0]["penalty"]) if defects_card else "")
        for d in defects_card:
            print("  %-4s %-14s %2d  %-28s 例外: %s" % (d["id"], d["name"], d["penalty"], d["check"], d["exception"][:34]))
        print("\n硬门禁：")
        for g in card["hard_gates"]:
            print("  - %s" % g)
        rp = card.get("rework_policy", {})
        print("\n返工策略：%s（先自返工 %s 轮，仍 <98 才报主人）" % (rp.get("mode", "?"), rp.get("rounds_before_reporting", 1)))
        return 0

    if not args.scores:
        ap.print_help()
        return 2

    scores, gates, defects_from_json = parse_scores(args.scores)
    if args.gates:
        gates = [g.strip() for g in args.gates.split(",") if g.strip()]

    hits, exempts, clean_declared = parse_defects(args.defects)
    if not args.defects and defects_from_json:
        hits, exempts, clean_declared = parse_defects(",".join(defects_from_json))

    table_missing = []
    if args.defect_table:
        table_missing = check_defect_table(args.defect_table)
        if table_missing:
            gates = list(gates) + ["missing_defect_table"]

    unknown_defects = [h for h in hits if h not in dmap]
    if unknown_defects:
        print("警告：未知红线 %s（照常计入 fail）" % unknown_defects, file=sys.stderr)

    missing = [d["id"] for d in card["dimensions"] if d["id"] not in scores]
    if missing:
        print("缺分：%s（十二维必须全打）" % ", ".join(missing), file=sys.stderr)
        return 2

    total = 0.0
    detail = []
    for d in card["dimensions"]:
        got = scores[d["id"]]
        w = d["weight"]
        if got > w:
            print("警告：%s 分数 %.1f 超过权重 %d，按 %d 计" % (d["id"], got, w, w), file=sys.stderr)
            got = w
        total += got
        detail.append({"id": d["id"], "name": d["name"], "got": got, "weight": w, "lost": w - got})
    total = round(total, 1)

    known = set(card["hard_gates"])
    unknown = [g for g in gates if g not in known]
    if unknown:
        print("警告：未知门禁项 %s（照常计入 fail）" % unknown, file=sys.stderr)

    defect_fail = bool(hits)
    gate_fail = bool(gates)

    band = None
    for b in card["bands"]:
        if b["min"] <= total <= b["max"]:
            band = b
            break

    if defect_fail:
        verdict = "DEFECT_HIT"
        band_action = "fix_defects_first"
    elif gate_fail:
        verdict = "FAIL"
        band_action = "hard_gate"
    elif total >= card["pass_threshold"]:
        verdict = "PASS"
        band_action = "deliver"
    else:
        verdict = "NOT_PASS"
        band_action = band["action"] if band else "unknown"

    lost = sorted([d for d in detail if d["lost"] > 0], key=lambda d: -d["lost"])
    need = round(card["pass_threshold"] - total, 1)
    rp = card.get("rework_policy", {})
    rounds = rp.get("rounds_before_reporting", 1)

    L = []
    L.append("SCORE: %g/%d" % (total, card["scale"]))
    L.append("DEFECTS: %s" % ("clean" if not hits else "%d HIT → %s" % (len(hits), ", ".join(hits))))
    if exempts:
        L.append("EXEMPT: %s（必须写依据）" % ", ".join(exempts))
    L.append("GATE: %s" % ("pass" if not gate_fail else "fail(%s)" % ", ".join(gates)))
    L.append("VERDICT: %s" % verdict)
    L.append("")
    L.append("各维：")
    for d in detail:
        flag = "▲" if d["lost"] else " "
        L.append("  %s %-4s %-12s %4.0f/%2d  (失 %g)" % (flag, d["id"], d["name"], d["got"], d["weight"], d["lost"]))

    L.append("")
    if hits:
        L.append("红线命中（-4 已超过 98 分的 2 分余量，先清零，别讨论分数）：")
        for h in hits:
            info = dmap.get(h)
            if info:
                L.append("  ✗ %s %s  — 查法 %s" % (h, info["name"], info["check"]))
                L.append("     例外：%s" % info["exception"])
            else:
                L.append("  ✗ %s（不在卡里，人工确认）" % h)
        L.append("")

    if verdict == "PASS":
        L.append("→ 通过。写 review/PASS.md（分数 + 27 行红线表 + 各维证据 + 时间戳）后交付。")
    elif verdict == "DEFECT_HIT":
        L.append("→ 不通过。按上面的命中项逐条修，修完重判这 %d 条。" % len(hits))
        L.append("  返工纪律：只改被扣分项，不重做整体；结论写进 ledger（<slice>:review:round2）。")
    elif verdict == "FAIL":
        L.append("→ 硬门禁命中，总分作废，先修门禁项：")
        for g in gates:
            L.append("  - %s" % g)
        if table_missing:
            L.append("    缺的判定行：%s" % ", ".join(table_missing))
    else:
        if need > 0:
            L.append("距 98 差 %g 分。按权重排序的补分点：" % need)
            acc = 0
            for d in lost[:5]:
                acc += d["lost"]
                L.append("  · %s %s（可补 %g）" % (d["id"], d["name"], d["lost"]))
            L.append("  （理论可补合计 %g）" % acc)

    if verdict != "PASS":
        L.append("")
        L.append("REWORK（第 1 轮，自己改，不打扰主人）：")
        L.append("  python gate.py --scores scores.json --defects \"<修完后仍 HIT 的>\" --defect-table review/defects.md")
        L.append("  改完仍 <98 → 才发下面这段给主人：")
        L.append("")
        L.append("ASK_USER:")
        L.append("  3A 审核完成：%g/100，红线 %s（已自返工 %d 轮）" % (
            total, "未命中" if not hits else "命中 %s" % ", ".join(hits), rounds))
        L.append("  到 98 的最小改动：________________（逐条写维度/红线与预计加分）")
        L.append("  选一个： A 按最小改动再返工 / B 整条赛道重做 / C 缩范围后再评 / D 接受当前分数交付")

    print("\n".join(L))

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"score": total, "verdict": verdict, "band": band_action,
                       "gates": gates, "defects_hit": hits, "defects_exempt": exempts,
                       "defect_table_missing": table_missing,
                       "dimensions": detail, "need_to_pass": need,
                       "threshold": card["pass_threshold"]}, f, ensure_ascii=False, indent=1)
        print("\njson → %s" % args.json)

    return 0 if verdict == "PASS" else 3


if __name__ == "__main__":
    sys.exit(main())
