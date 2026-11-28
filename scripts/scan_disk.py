#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
game-forge · 本机资源扫盘（首次运行必跑）

扫描本机：引擎、工具链、可复用资产（模型/贴图/音频/字体）、旧游戏工程。
结果写 memory/inventory.json + memory/INVENTORY.md，供后续所有赛道「先查账」用。

用法：
  python scan_disk.py                        # 默认：用户目录 + Program Files + 其他盘根
  python scan_disk.py --budget 300 --depth 7
  python scan_disk.py --roots "%USERPROFILE%\\Documents" --out memory/inventory.json
  python scan_disk.py --quick                # 只探引擎与工具链，不扫资产（10 秒内）
"""
import argparse
import json
import os
import shutil
import sys

# Windows console default codepage is GBK; arrows/box glyphs crash it. Force UTF-8.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import time
from datetime import datetime

SCHEMA = "game-forge/inventory/v1"

# ---------------------------------------------------------------- 分类表
EXT_KIND = {
    # 3D
    ".fbx": "model", ".obj": "model", ".glb": "model", ".gltf": "model",
    ".blend": "model", ".ma": "model", ".mb": "model", ".max": "model",
    ".c4d": "model", ".stl": "model", ".usd": "model", ".usda": "model",
    ".usdc": "model", ".ply": "model", ".dae": "model", ".3ds": "model",
    ".vox": "model", ".spr": "model",
    # 贴图
    ".png": "texture", ".jpg": "texture", ".jpeg": "texture", ".tga": "texture",
    ".psd": "texture", ".exr": "texture", ".hdr": "texture", ".dds": "texture",
    ".ktx2": "texture", ".bmp": "texture", ".webp": "texture", ".tif": "texture",
    ".tiff": "texture",
    # 音频
    ".wav": "audio", ".mp3": "audio", ".ogg": "audio", ".flac": "audio",
    ".aiff": "audio", ".m4a": "audio", ".opus": "audio",
    # 字体
    ".ttf": "font", ".otf": "font", ".woff": "font", ".woff2": "font",
    # 工程/场景
    ".unity": "scene", ".prefab": "scene", ".tscn": "scene", ".scn": "scene",
    ".umap": "scene", ".uasset": "uasset", ".anim": "anim", ".controller": "anim",
    ".mat": "material", ".shader": "shader", ".shadergraph": "shader",
    # 视频/参考
    ".mp4": "video", ".mov": "video", ".webm": "video",
}

SKIP_DIR_NAMES = {
    "windows", "windows.old", "$recycle.bin", "system volume information",
    "node_modules", ".git", ".svn", ".hg", "__pycache__", ".cache", "cache",
    "temp", "tmp", "logs", "crashdumps", "driverstore", "winsxs",
    "servicing", "installer", "assembly", "microsoft", "windowsapps",
    "packages", "dist-info", "site-packages", "venv", ".venv", "env",
    "appdata",  # 单独允许 Local/Roaming 下的少数目录，见 EXTRA_
    "obj", "bin", "library", "librarycache", "build", ".gradle",
    "programdata", "recovery", "perflogs", "msocache",
    "backup", "backups", ".trash", ".trashes",
    # 聊天/录屏/网盘镜像等噪声（体积大、与游戏资产无关，扫进来只会挤爆预算）
    "xwechat_files", "wechat_files", "wechat_backup", "videos", "captures",
    "screen recordings", "onedrive", "dropbox", "baidunetdiskdownload",
    ".dsh", ".ollama", ".conda", ".nuget", ".gradle-cache",
}

# 名字里含这些片段就跳过（正则，防 Chat 导出目录这种随机后缀）
SKIP_DIR_PATTERNS = (
    "wechat_chat_export", "chat_export", "wxid_", "msg_export", "chatlog",
    "\\temp\\", "\\cache\\",
)

# 例外：这些名字即使在 SKIP 里也进（比如 Unity 的 Library 有用但太大，不进）
ALLOW_DIR_NAMES = {"assets", "content", "materials", "textures", "audio", "sfx",
                   "fonts", "models", "meshes", "animations", "vfx", "ui",
                   "art", "artwork", "resources", "raw", "source_assets"}

COLLECT_KINDS = {"model", "texture", "audio", "font", "material", "shader",
                 "anim", "scene", "video", "uasset"}

MAX_ASSETS = 20000          # 资产清单上限（超出记 truncated）
MAX_SCAN_ENTRIES = 900000   # 目录项预算，防卡死


def human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return "%.1f%s" % (n, unit)
        n /= 1024.0


def should_skip_dir(name):
    low = name.lower()
    if low in ALLOW_DIR_NAMES:
        return False
    if low in SKIP_DIR_NAMES:
        return True
    for p in SKIP_DIR_PATTERNS:
        if p.strip("\\") in low:
            return True
    return False


def kind_of(path):
    ext = os.path.splitext(path)[1].lower()
    return EXT_KIND.get(ext)


# ---------------------------------------------------------------- 工具链
def detect_toolchain():
    names = ["python", "python3", "node", "npm", "pnpm", "git", "ffmpeg",
             "ffprobe", "magick", "convert", "7z", "blender", "godot",
             "dotnet", "java", "cargo", "go", "cmake"]
    out = {}
    for n in names:
        p = shutil.which(n)
        if p:
            out[n] = p
    # 固定路径兜底
    fixed = {
        "unity_hub": r"C:\Program Files\Unity Hub\Unity Hub.exe",
        "unity_editor_dir": r"C:\Program Files\Unity\Hub\Editor",
        "blender_dir": r"C:\Program Files\Blender Foundation",
        "epic_dir": r"C:\Program Files\Epic Games",
        "adobe": r"C:\Program Files\Adobe",
    }
    for k, v in fixed.items():
        if os.path.exists(v):
            out[k] = v
    return out


def detect_engines():
    engines = []
    # Unity
    edir = r"C:\Program Files\Unity\Hub\Editor"
    if os.path.isdir(edir):
        for v in sorted(os.listdir(edir)):
            exe = os.path.join(edir, v, "Editor", "Unity.exe")
            if os.path.isfile(exe):
                engines.append({"engine": "unity", "version": v, "path": exe,
                                "headless": os.path.join(edir, v, "Editor", "Unity.exe")})
    # Blender
    bdir = r"C:\Program Files\Blender Foundation"
    if os.path.isdir(bdir):
        for v in sorted(os.listdir(bdir)):
            exe = os.path.join(bdir, v, "blender.exe")
            if os.path.isfile(exe):
                engines.append({"engine": "blender", "version": v.replace("Blender ", ""),
                                "path": exe})
    # Unreal
    edir2 = r"C:\Program Files\Epic Games"
    if os.path.isdir(edir2):
        for v in sorted(os.listdir(edir2)):
            if v.upper().startswith("UE_"):
                engines.append({"engine": "unreal", "version": v[3:], "path": os.path.join(edir2, v)})
    # Godot（PATH 或常见目录）
    for cand in ["godot", "godot4", "Godot_v4"]:
        p = shutil.which(cand)
        if p:
            engines.append({"engine": "godot", "version": "unknown(path)", "path": p})
            break
    # 网页栈：node 侧包
    for pkgroot in [os.path.expanduser("~"), r"C:\Users\Public"]:
        pass
    return engines


def detect_web_stack():
    """探测全局 node 包里的 three / phaser / pixi。"""
    out = {}
    try:
        base = os.path.join(os.environ.get("APPDATA", ""), "npm", "node_modules")
        for name in ("three", "phaser", "pixi.js", "playwright", "puppeteer"):
            p = os.path.join(base, name, "package.json")
            if os.path.isfile(p):
                try:
                    with open(p, "r", encoding="utf-8", errors="ignore") as f:
                        j = json.load(f)
                    out[name] = j.get("version", "?")
                except Exception:
                    out[name] = "?"
    except Exception:
        pass
    return out


# ---------------------------------------------------------------- 先验工程
PRIOR_MARKERS = [
    ("godot", "project.godot"),
    ("unity", os.path.join("ProjectSettings", "ProjectVersion.txt")),
    ("defold", "game.project"),
    ("love2d", "main.lua"),
]


def detect_prior_projects(roots, depth_cap=7, budget_end=None, entries=None):
    """找旧游戏工程（有引擎标记文件的目录）。"""
    found = []
    seen = set()
    for root in roots:
        if not os.path.isdir(root):
            continue
        base_depth = root.rstrip("\\/").count(os.sep)
        stack = [root]
        while stack:
            if budget_end and time.time() > budget_end:
                return found
            cur = stack.pop()
            try:
                depth = cur.rstrip("\\/").count(os.sep) - base_depth
            except Exception:
                continue
            if depth > depth_cap:
                continue
            try:
                with os.scandir(cur) as it:
                    names = []
                    for e in it:
                        entries[0] += 1
                        try:
                            if e.is_dir(follow_symlinks=False):
                                if should_skip_dir(e.name):
                                    continue
                                stack.append(e.path)
                            else:
                                names.append(e.name)
                        except OSError:
                            continue
            except OSError:
                continue
            low_names = {n.lower() for n in names}
            for eng, marker in PRIOR_MARKERS:
                if os.path.basename(marker).lower() in low_names or \
                   (os.sep in marker and os.path.isdir(os.path.join(cur, os.path.dirname(marker)))):
                    if cur in seen:
                        continue
                    seen.add(cur)
                    found.append({"engine_guess": eng, "path": cur,
                                  "marker": os.path.basename(marker), "size": dir_size(cur, 4000)})
            if any(n.lower().endswith(".uproject") for n in names):
                if cur not in seen:
                    seen.add(cur)
                    found.append({"engine_guess": "unreal", "path": cur,
                                  "marker": "*.uproject", "size": dir_size(cur, 4000)})
    return found


def dir_size(path, max_files=3000):
    total = 0
    n = 0
    for r, ds, fs in os.walk(path):
        for f in fs:
            try:
                total += os.path.getsize(os.path.join(r, f))
            except OSError:
                pass
            n += 1
            if n >= max_files:
                return total
    return total


# ---------------------------------------------------------------- 资产扫描
def scan_assets(specs, budget_end, entries):
    """specs: [(root, depth), ...]"""
    assets = []
    collections = {}
    truncated = False
    for root, depth in specs:
        if not os.path.isdir(root):
            continue
        base_depth = root.rstrip("\\/").count(os.sep)
        stack = [root]
        while stack:
            if time.time() > budget_end:
                return assets, collections, True
            cur = stack.pop()
            depth_now = cur.rstrip("\\/").count(os.sep) - base_depth
            if depth_now > depth:
                continue
            try:
                with os.scandir(cur) as it:
                    items = list(it)
            except OSError:
                continue
            for e in items:
                entries[0] += 1
                if entries[0] > MAX_SCAN_ENTRIES:
                    return assets, collections, True
                try:
                    if e.is_dir(follow_symlinks=False):
                        if should_skip_dir(e.name):
                            continue
                        if e.name.startswith("."):
                            continue
                        stack.append(e.path)
                    else:
                        k = kind_of(e.name)
                        if not k or k not in COLLECT_KINDS:
                            continue
                        try:
                            st = e.stat()
                        except OSError:
                            continue
                        if st.st_size < 1024:      # 忽略 1KB 以下的碎片
                            continue
                        if len(assets) < MAX_ASSETS:
                            assets.append({"path": e.path, "kind": k,
                                           "size": st.st_size, "mtime": int(st.st_mtime)})
                        else:
                            truncated = True
                        d = collections.setdefault(os.path.dirname(e.path),
                                                   {"model": 0, "texture": 0, "audio": 0,
                                                    "font": 0, "video": 0, "other": 0,
                                                    "size": 0})
                        d[k if k in d else "other"] += 1
                        d["size"] += st.st_size
                except OSError:
                    continue
    return assets, collections, truncated


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    default_out = os.path.join(os.path.dirname(here), "memory", "inventory.json")
    ap.add_argument("--out", default=default_out)
    ap.add_argument("--roots", nargs="*", default=None)
    ap.add_argument("--depth", type=int, default=6)
    ap.add_argument("--budget", type=int, default=240, help="扫盘时间预算（秒）")
    ap.add_argument("--quick", action="store_true", help="只探引擎与工具链")
    ap.add_argument("--no-md", action="store_true", help="不写 INVENTORY.md")
    args = ap.parse_args()

    t0 = time.time()
    budget_end = t0 + args.budget
    entries = [0]

    home = os.path.expanduser("~")
    if args.roots:
        specs = [(r, args.depth) for r in args.roots]
    else:
        # 按目录价值分配深度：用户目录挖深，Program Files 只看引擎，其他盘浅看
        specs = [(home, args.depth)]
        for pf in [r"C:\Program Files", r"C:\Program Files (x86)"]:
            if os.path.isdir(pf):
                specs.append((pf, min(4, args.depth)))
        for drive in ["D:", "E:", "F:"]:
            p = drive + "\\"
            if os.path.isdir(p):
                specs.append((p, min(3, args.depth)))
    roots = [s[0] for s in specs]

    print("[1/4] 工具链 …", flush=True)
    toolchain = detect_toolchain()
    print("[2/4] 引擎 …", flush=True)
    engines = detect_engines()
    web = detect_web_stack()

    prior, assets, collections, truncated = [], [], {}, False
    if not args.quick:
        print("[3/4] 旧工程 …", flush=True)
        # 旧工程只扫用户目录，避免 Program Files 噪声
        prior = detect_prior_projects([home], depth_cap=min(args.depth, 7),
                                      budget_end=budget_end - 30, entries=entries)
        print("[3/4] 资产（预算 %ss）…" % args.budget, flush=True)
        assets, collections, truncated = scan_assets(specs, budget_end, entries)

    # 大目录优先
    colls = sorted(collections.items(), key=lambda kv: -kv[1]["size"])[:200]
    collections_out = [{"dir": d, "counts": c, "size": c["size"]} for d, c in colls]

    fonts = [a["path"] for a in assets if a["kind"] == "font"][:300]
    by_kind = {}
    total_bytes = 0
    for a in assets:
        by_kind[a["kind"]] = by_kind.get(a["kind"], 0) + 1
        total_bytes += a["size"]

    assets_capped = len(assets) >= MAX_ASSETS
    inv = {
        "schema": SCHEMA,
        "scanned_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "host": os.environ.get("COMPUTERNAME", "unknown"),
        "platform": sys.platform,
        "scan_seconds": round(time.time() - t0, 1),
        "roots": roots,
        "depth": args.depth,
        "entries_visited": entries[0],
        "assets_capped": assets_capped,
        "truncated": bool(truncated),
        "toolchain": toolchain,
        "engines": engines,
        "web_stack": web,
        "prior_projects": prior,
        "assets_by_kind": by_kind,
        "assets_total_size": total_bytes,
        "collections": collections_out,
        "fonts": fonts,
        "assets": assets,
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(inv, f, ensure_ascii=False, indent=1)

    print("[4/4] 汇总 …", flush=True)
    if not args.no_md:
        md_path = os.path.join(os.path.dirname(os.path.abspath(args.out)), "INVENTORY.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(render_md(inv))
        print("  -> %s" % md_path)

    print("\n完成：%s（%.1fs，访问 %d 项）" % (args.out, inv["scan_seconds"], entries[0]))
    print("引擎 %d · 旧工程 %d · 资产 %d 个 / %s"
          % (len(engines), len(prior), len(assets), human(total_bytes)))
    if truncated:
        print("⚠ 扫盘被时间/条目上限打断（访问 %d 项），结果不完整 → 加大 --budget / --depth"
              % entries[0])
    if assets_capped:
        print("ℹ 资产明细清单封顶 %d 条（collections 汇总仍是全量）；要全明细调大 MAX_ASSETS"
              % MAX_ASSETS)


def render_md(inv):
    L = []
    L.append("# 本机资源账本（INVENTORY）\n")
    L.append("> 由 `scripts/scan_disk.py` 自动生成，勿手改。时间：%s\n" % inv["scanned_at"])
    L.append("主机 `%s` · 平台 %s · 扫了 %.1fs · 访问 %d 个目录项%s\n" %
             (inv["host"], inv["platform"], inv["scan_seconds"], inv["entries_visited"],
              "（**已截断**，建议重扫）" if inv.get("truncated") else ""))
    L.append("\n## 1. 引擎\n")
    if inv["engines"]:
        L.append("| 引擎 | 版本 | 路径 |\n|---|---|---|")
        for e in inv["engines"]:
            L.append("| %s | %s | `%s` |" % (e["engine"], e["version"], e["path"]))
    else:
        L.append("无本地引擎。走网页栈（three/phaser/pixi）或先装引擎。")
    L.append("\n## 2. 工具链\n")
    for k, v in sorted(inv["toolchain"].items()):
        L.append("- `%s` → `%s`" % (k, v))
    if inv.get("web_stack"):
        L.append("\n## 3. 网页栈\n")
        for k, v in inv["web_stack"].items():
            L.append("- %s %s" % (k, v))
    L.append("\n## 4. 旧工程（可复用候选）\n")
    if inv["prior_projects"]:
        L.append("| 引擎 | 路径 | 体量 |\n|---|---|---|")
        for p in inv["prior_projects"]:
            L.append("| %s | `%s` | %s |" % (p["engine_guess"], p["path"], human(p["size"])))
    else:
        L.append("无。")
    L.append("\n## 5. 资产分布\n")
    if inv["assets_by_kind"]:
        L.append("| 类型 | 数量 |\n|---|---|")
        for k, v in sorted(inv["assets_by_kind"].items(), key=lambda kv: -kv[1]):
            L.append("| %s | %d |" % (k, v))
        L.append("\n合计 %s" % human(inv["assets_total_size"]))
    L.append("\n## 6. 最大资产目录 Top 30\n")
    L.append("| 目录 | 体量 | 模型 | 贴图 | 音频 |\n|---|---|---|---|---|")
    for c in inv["collections"][:30]:
        n = c["counts"]
        L.append("| `%s` | %s | %d | %d | %d |" %
                 (c["dir"], human(c["size"]), n.get("model", 0), n.get("texture", 0), n.get("audio", 0)))
    if inv["fonts"]:
        L.append("\n## 7. 字体（前 40）\n")
        for p in inv["fonts"][:40]:
            L.append("- `%s`" % p)
    L.append("\n## 8. 怎么用这本账\n")
    L.append("1. 任何赛道动手前先按类型/目录搜本文件，能复用就复用（见 `references/50-resource.md` 的 delta 微改要求）。")
    L.append("2. 复用要在 `memory/provenance.json` 记来源与本机路径。")
    L.append("3. 扫盘结果会过期：新增资源后重跑 `python scripts/scan_disk.py`。")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
