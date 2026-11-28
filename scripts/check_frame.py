#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
game-forge · 画面空白/黑屏检查（check_frame）

核心判据是 blank（距最近结构边 > R 像素的面积占比），不是「低方差」——
低多边形/平涂风格到处是低方差，但那不叫空白。判据与阈值见 references/70-quality.md。

单帧：
  python check_frame.py shot.png
  python check_frame.py evidence/*.png --json out.json
  python check_frame.py shot.png --kind ui         # UI/菜单帧：跳过 content_bbox

序列（静止/黑屏/闪烁）：
  python check_frame.py --seq frames/ --fps 30 --still 1.2

标定（先量一遍再定阈值）：
  python check_frame.py --calibrate ref1.png ref2.png

退出码：0 全 PASS（允许 WARN）；1 有 FAIL；2 用法/读图错误。
"""
import argparse
import glob
import json
import os
import sys

# Windows console default codepage is GBK; arrows/box glyphs crash it. Force UTF-8.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


try:
    import numpy as np
    from PIL import Image
except Exception as e:  # noqa
    print("需要 numpy + Pillow：pip install numpy pillow\n%s" % e, file=sys.stderr)
    sys.exit(2)

# ---- 阈值（--style 切换整套）
STYLES = {
    # 写实/3A：细节必须满，空白容忍低
    "realistic": {"blank": 0.34, "blank_warn": 0.24, "edge": 0.012, "edge_warn": 0.018,
                  "colors": 600, "colors_warn": 1200},
    # 低多边形/平涂/风格化：允许大色块，但不许真空
    "stylized":  {"blank": 0.42, "blank_warn": 0.32, "edge": 0.006, "edge_warn": 0.010,
                  "colors": 150, "colors_warn": 350},
    # 极简/单色 UI
    "minimal":   {"blank": 0.55, "blank_warn": 0.45, "edge": 0.003, "edge_warn": 0.006,
                  "colors": 40,  "colors_warn": 120},
}
CELL_MAX_FAIL = 0.92
CELL_MAX_WARN = 0.80
BRIGHT_FAIL = 0.03

PROXY = 320        # 分析用短边基准（长边按比例）
DETAIL_R = 7       # 「附近多少像素内没有结构」算空白
EDGE_EPS = 0.010   # 梯度幅值低于此不算结构


def _max_filter(a, r):
    """r 半径最大值滤波（分离式，够用且快）。"""
    out = a.copy()
    for _ in range(r):
        cur = out.copy()
        out[1:, :] = np.maximum(out[1:, :], cur[:-1, :])
        cur = out.copy()
        out[:-1, :] = np.maximum(out[:-1, :], cur[1:, :])
        cur = out.copy()
        out[:, 1:] = np.maximum(out[:, 1:], cur[:, :-1])
        cur = out.copy()
        out[:, :-1] = np.maximum(out[:, :-1], cur[:, 1:])
    return out


def load(path, short=PROXY):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    s = short / float(min(w, h))
    if s < 1.0:
        im = im.resize((max(1, int(round(w * s))), max(1, int(round(h * s)))), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255.0
    gray = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    return a, gray, (w, h)


def metrics(path, kind="scene", style="stylized"):
    T = STYLES[style]
    a, gray, orig = load(path)
    h, w = gray.shape
    if h < 16 or w < 16:
        return {"path": path, "verdict": "FAIL", "reasons": ["image too small"]}

    # 1) 结构图：粗尺度梯度（先轻度模糊抑制噪点）
    k = gray
    k = (k + np.roll(k, 1, 0) + np.roll(k, -1, 0) + np.roll(k, 1, 1) + np.roll(k, -1, 1)) / 5.0
    gx = np.abs(np.diff(k, axis=1, prepend=k[:, :1]))
    gy = np.abs(np.diff(k, axis=0, prepend=k[:1, :]))
    G = np.maximum(gx, gy)
    edge_density = float(G.mean())

    # 2) 空白：半径 DETAIL_R 内没有结构
    blank_mask = _max_filter(G, DETAIL_R) < EDGE_EPS
    blank_ratio = float(blank_mask.mean())

    # 3) 九宫格最空
    ys = np.linspace(0, h, 4).astype(int)
    xs = np.linspace(0, w, 4).astype(int)
    cells = []
    for i in range(3):
        for j in range(3):
            c = blank_mask[ys[i]:ys[i + 1], xs[j]:xs[j + 1]]
            if c.size:
                cells.append(float(c.mean()))
    cell_max = max(cells)

    # 4) 亮度
    brightness = float(gray.mean())

    # 5) 内容包围盒
    border = np.concatenate([a[0, :, :], a[-1, :, :], a[:, 0, :], a[:, -1, :]], axis=0)
    bg = np.median(border, axis=0)
    mask = np.abs(a - bg).max(axis=2) > 0.05
    if mask.mean() < 0.005:
        content_bbox = 0.0
    else:
        rows = np.where(mask.any(axis=1))[0]
        cols = np.where(mask.any(axis=0))[0]
        content_bbox = float(((rows[-1] - rows[0] + 1) * (cols[-1] - cols[0] + 1)) / float(h * w))

    # 6) 颜色丰富度
    q = (a * 31).astype(np.uint8)
    packed = (q[..., 0].astype(np.uint32) << 10) | (q[..., 1].astype(np.uint32) << 5) | q[..., 2]
    distinct = int(np.unique(packed).size)

    # 7) 诊断用：低方差块占比（平涂风格天然高，只报不判）
    b = 4
    bh, bw = h // b, w // b
    blocks = gray[:bh * b, :bw * b].reshape(bh, b, bw, b)
    low_var = float((blocks.std(axis=(1, 3)) < 3.0 / 255.0).mean())

    m = {"path": path, "orig": list(orig), "w": w, "h": h,
         "blank": round(blank_ratio, 4), "cell_max": round(cell_max, 4),
         "edge": round(edge_density, 4), "brightness": round(brightness, 4),
         "content_bbox": round(content_bbox, 4), "colors": distinct,
         "low_var": round(low_var, 3), "style": style, "kind": kind,
         "verdict": "PASS", "reasons": []}

    def bump(sev, msg):
        order = {"PASS": 0, "WARN": 1, "FAIL": 2}
        if order[sev] > order[m["verdict"]]:
            m["verdict"] = sev
        m["reasons"].append(("[FAIL] " if sev == "FAIL" else "[warn] ") + msg)

    if brightness < BRIGHT_FAIL:
        bump("FAIL", "brightness=%.3f 黑屏" % brightness)
    if blank_ratio > T["blank"]:
        bump("FAIL", "blank=%.2f > %.2f（距结构 %.0fpx 内无细节的面积过大）"
             % (blank_ratio, T["blank"], DETAIL_R))
    elif blank_ratio > T["blank_warn"]:
        bump("WARN", "blank=%.2f > %.2f" % (blank_ratio, T["blank_warn"]))
    if cell_max > CELL_MAX_FAIL:
        bump("FAIL", "cell_max=%.2f > %.2f（某一格基本是空的）" % (cell_max, CELL_MAX_FAIL))
    elif cell_max > CELL_MAX_WARN:
        bump("WARN", "cell_max=%.2f > %.2f" % (cell_max, CELL_MAX_WARN))
    if edge_density < T["edge"]:
        bump("FAIL", "edge=%.4f < %.4f（细节量不足）" % (edge_density, T["edge"]))
    elif edge_density < T["edge_warn"]:
        bump("WARN", "edge=%.4f < %.4f" % (edge_density, T["edge_warn"]))
    if distinct < T["colors"]:
        bump("FAIL" if distinct < T["colors"] * 0.5 else "WARN",
             "colors=%d < %d（色彩贫乏）" % (distinct, T["colors"]))
    elif distinct < T["colors_warn"]:
        bump("WARN", "colors=%d < %d（偏单调）" % (distinct, T["colors_warn"]))
    if kind != "ui" and content_bbox < 0.55:
        bump("FAIL" if content_bbox < 0.40 else "WARN",
             "content_bbox=%.2f（内容只占一小块）" % content_bbox)
    return m


def expand(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for ext in ("png", "jpg", "jpeg", "webp", "bmp"):
                out += sorted(glob.glob(os.path.join(p, "**", "*." + ext), recursive=True))
        else:
            g = sorted(glob.glob(p))
            out += g if g else ([p] if os.path.isfile(p) else [])
    seen, res = set(), []
    for p in out:
        ap = os.path.abspath(p)
        if ap not in seen:
            seen.add(ap)
            res.append(p)
    return res


def seq_check(files, fps, still_sec):
    prev = None
    diffs = []
    blacks = []
    for i, f in enumerate(files):
        try:
            _, gray, _ = load(f)
        except Exception as e:
            print("跳过 %s：%s" % (f, e), file=sys.stderr)
            continue
        if gray.mean() < BRIGHT_FAIL:
            blacks.append({"frame": i, "file": f, "brightness": round(float(gray.mean()), 4)})
        if prev is not None and prev.shape == gray.shape:
            diffs.append({"frame": i, "file": f, "diff": round(float(np.abs(gray - prev).mean()), 5)})
        prev = gray
    static_runs = []
    if diffs:
        thr, run_start, run_end = 0.002, None, None
        for d in diffs:
            if d["diff"] < thr:
                if run_start is None:
                    run_start = d["frame"]
                run_end = d["frame"]
            else:
                if run_start is not None and (run_end - run_start) / float(fps) >= still_sec:
                    static_runs.append({"from": run_start, "to": run_end,
                                        "seconds": round((run_end - run_start) / float(fps), 2)})
                run_start = None
        if run_start is not None and (run_end - run_start) / float(fps) >= still_sec:
            static_runs.append({"from": run_start, "to": run_end,
                                "seconds": round((run_end - run_start) / float(fps), 2)})
    flicker = []
    if len(diffs) > 3:
        vals = np.array([d["diff"] for d in diffs])
        mu = float(vals.mean()) or 1e-6
        flicker = [d for d in diffs if d["diff"] > 3.0 * mu and d["diff"] > 0.02][:20]
    return {"frames": len(files), "black_frames": blacks, "static_runs": static_runs,
            "flicker": flicker,
            "verdict": "FAIL" if blacks else ("WARN" if (static_runs or flicker) else "PASS")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--seq", default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--still", type=float, default=1.2)
    ap.add_argument("--kind", default="scene", choices=["scene", "ui", "portrait"])
    ap.add_argument("--style", default="stylized", choices=list(STYLES))
    ap.add_argument("--calibrate", nargs="*", default=None, help="只打原始指标，不判")
    ap.add_argument("--json", default=None)
    args = ap.parse_args()

    if args.calibrate is not None:
        files = expand(args.calibrate)
        print("%-34s %6s %6s %7s %6s %6s %6s" % ("file", "blank", "cell", "edge", "colors", "lowvar", "bri"))
        for f in files:
            try:
                m = metrics(f, args.kind, args.style)
            except Exception as e:
                print("%-34s  读图失败 %s" % (os.path.basename(f)[:34], e))
                continue
            print("%-34s %6.3f %6.3f %7.4f %6d %6.3f %6.3f"
                  % (os.path.basename(f)[:34], m["blank"], m["cell_max"], m["edge"],
                     m["colors"], m["low_var"], m["brightness"]))
        return 0

    if args.seq:
        files = expand([args.seq])
        if not files:
            print("序列目录里没有图片：%s" % args.seq, file=sys.stderr)
            return 2
        r = seq_check(files, args.fps, args.still)
        print("序列检查 %d 帧 → %s" % (r["frames"], r["verdict"]))
        for b in r["black_frames"][:10]:
            print("  黑屏 #%d %s（%.3f）" % (b["frame"], os.path.basename(b["file"]), b["brightness"]))
        for s in r["static_runs"][:10]:
            print("  静止 #%d–#%d（%.2fs）" % (s["from"], s["to"], s["seconds"]))
        for f in r["flicker"][:10]:
            print("  闪烁 #%d diff=%.4f" % (f["frame"], f["diff"]))
        if args.json:
            with open(args.json, "w", encoding="utf-8") as fh:
                json.dump(r, fh, ensure_ascii=False, indent=1)
        return 0 if r["verdict"] != "FAIL" else 1

    files = expand(args.paths)
    if not files:
        ap.print_help()
        return 2

    results, bad = [], 0
    for f in files:
        try:
            m = metrics(f, args.kind, args.style)
        except Exception as e:
            print("读图失败 %s：%s" % (f, e), file=sys.stderr)
            bad += 1
            continue
        results.append(m)
        print("%-5s %s" % (m["verdict"], os.path.basename(f)))
        print("      blank=%.3f cell=%.2f edge=%.4f colors=%d bri=%.3f bbox=%.2f"
              % (m["blank"], m["cell_max"], m["edge"], m["colors"],
                 m["brightness"], m["content_bbox"]))
        for r in m["reasons"]:
            print("      %s" % r)

    fails = [m for m in results if m["verdict"] == "FAIL"]
    warns = [m for m in results if m["verdict"] == "WARN"]
    print("\n合计 %d：PASS %d · WARN %d · FAIL %d%s"
          % (len(results), len(results) - len(fails) - len(warns), len(warns), len(fails),
             "（%d 张读图失败）" % bad if bad else ""))
    if fails:
        print("FAIL：")
        for m in fails:
            print("  - %s" % m["path"])
        print("\n补空白（references/70-quality.md §1）：天空加云/渐变 → 中景剪影层 → "
              "前景遮挡 15–25% → 材质变化 → 边角信息。\n"
              "低多边形/平涂项目请加 `--style stylized`（或先 --calibrate 一帧参考图）。")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"style": args.style, "kind": args.kind, "results": results,
                       "summary": {"total": len(results), "fail": len(fails), "warn": len(warns)}},
                      fh, ensure_ascii=False, indent=1)
        print("json → %s" % args.json)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
