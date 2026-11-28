#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pack_local_assets.py — 把本机现成素材打包进项目（带变换、去重、体积预算、来源台账）

主人：把电脑上的东西打包一下。
这个脚本就是那件事：按清单从本机抓素材，复制/缩放/转码/响度归一，落到
<project>/vendor_local/，同时写 manifest.json + provenance.json（delta 可审计）。

用法:
  python pack_local_assets.py --project D:/proj --manifest pack.json
  python pack_local_assets.py --project D:/proj --manifest pack.json --dry-run
  python pack_local_assets.py --project D:/proj --manifest pack.json --budget-mb 200 --zip
  python pack_local_assets.py --list-ops

清单格式（pack.json）:
{
  "items": [
    {"src": "C:/素材/audio/skill", "glob": "**/*.mp3", "as": "audio/sfx/skill",
     "op": "audio_norm", "limit": 300,
     "transform": {"lufs": -16, "sr": 48000, "out_format": "ogg", "pitch": 0}},

    {"src": "C:/素材/image/character", "glob": "*.png", "as": "ui/portraits",
     "op": "image_resize", "limit": 120,
     "transform": {"max_w": 512, "max_h": 512, "format": "webp", "quality": 88}},

    {"src": "C:/素材/font/ui.ttf", "as": "fonts/ui.ttf", "op": "copy"},
    {"src": "C:/素材/models/rock.blend", "as": "models/prop_rock.blend", "op": "copy_mark"}
  ]
}

op:
  copy        原样复制（图像/音频/模型会给 delta 警告 —— 复用必须改）
  copy_mark   原样复制但标记 delta_note，明确「仅作占位/参考」
  image_resize  缩放 + 转格式（webp/jpg/png），保 alpha 自动选 png/webp
  audio_norm    重采样 + 响度归一 + 可选变调（ffmpeg；缺 ffmpeg 时降级 copy 并警告）

每条 item 的 `as` 是项目内目标子目录；单文件源则 `as` 当目标路径用。
"""

import argparse
import fnmatch
import glob as globmod
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

try:
    from PIL import Image
    HAS_PIL = True
    PIL_VERSION = getattr(Image, "__version__", "?")
except Exception:
    HAS_PIL = False
    PIL_VERSION = "缺失"

# ffmpeg 发现顺序：PATH → 常见安装位置 → %LOCALAPPDATA%\Programs 深扫（有些 Electron 应用会自带一份）
FFMPEG_CANDIDATES = [
    r"C:\ffmpeg\bin\ffmpeg.exe",
    r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
    os.path.join(os.environ.get("LOCALAPPDATA", "C:\\"), "Programs", "ffmpeg", "bin", "ffmpeg.exe"),
]
AUDIO_EXT = {".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac", ".webm"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tga", ".tif", ".tiff"}
MODEL_EXT = {".fbx", ".obj", ".glb", ".gltf", ".blend", ".dae", ".stl", ".ply"}
RAW_WARN_EXT = AUDIO_EXT | IMAGE_EXT | MODEL_EXT


def say(*a):
    print(*a, flush=True)


def find_ffmpeg():
    """PATH 优先；再试常见路径；最后在 LOCALAPPDATA 的 Programs 里深扫（有限深度，避免扫爆盘）。"""
    w = shutil.which("ffmpeg")
    if w:
        return w
    for c in FFMPEG_CANDIDATES:
        if os.path.isfile(c):
            return c
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")
    if base and os.path.isdir(base):
        for root, dirs, files in os.walk(base):
            if root.count(os.sep) - base.count(os.sep) > 4:
                dirs[:] = []
                continue
            if "ffmpeg.exe" in files:
                return os.path.join(root, "ffmpeg.exe")
    return None


def sha256(path, blocks=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(blocks)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f}{u}" if u == "B" else f"{n:.1f}{u}"
        n /= 1024.0
    return f"{n:.1f}GB"


def safe_name(p):
    base = os.path.basename(p)
    base = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", base)
    return base


def expand_sources(item):
    """返回 [(abs_src, rel_name)]"""
    src = os.path.expanduser(item["src"])
    pat = item.get("glob")
    out = []
    if os.path.isdir(src):
        if not pat:
            seen = []
            for root, dirs, files in os.walk(src):
                for f in files:
                    seen.append(os.path.join(root, f))
            out = [(p, os.path.relpath(p, src)) for p in seen]
        else:
            for p in globmod.glob(os.path.join(src, "**", pat), recursive=True):
                if os.path.isfile(p):
                    out.append((p, os.path.relpath(p, src)))
    elif os.path.isfile(src):
        out = [(src, os.path.basename(src))]
    else:
        # 允许通配符当 src
        for p in globmod.glob(os.path.expanduser(item["src"]), recursive=True):
            if os.path.isfile(p):
                out.append((p, os.path.basename(p)))
    out.sort(key=lambda t: t[1])
    lim = item.get("limit")
    if lim:
        out = out[:int(lim)]
    return out


def pick_out_ext(src, transform, op):
    if op == "image_resize":
        fmt = (transform.get("format") or "").lower()
        if fmt:
            return "." + ("jpg" if fmt in ("jpg", "jpeg") else fmt)
        return os.path.splitext(src)[1].lower()
    if op == "audio_norm":
        fmt = (transform.get("out_format") or "ogg").lower()
        return "." + fmt
    return os.path.splitext(src)[1].lower()


def do_image(src, dst, transform):
    if not HAS_PIL:
        return False, "no_pil"
    max_w = int(transform.get("max_w") or 1024)
    max_h = int(transform.get("max_h") or 1024)
    quality = int(transform.get("quality") or 88)
    im = Image.open(src)
    w, h = im.size
    scale = min(1.0, max_w / w if w else 1.0, max_h / h if h else 1.0)
    alpha = (im.mode in ("RGBA", "LA")) or ("transparency" in im.info)
    if scale < 0.999:
        im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
    ext = os.path.splitext(dst)[1].lower()
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if ext in (".jpg", ".jpeg"):
        im.convert("RGB").save(dst, "JPEG", quality=quality, optimize=True, progressive=True)
    elif ext == ".webp":
        im.save(dst, "WEBP", quality=quality, method=4)
    elif ext == ".png":
        im.save(dst, "PNG", optimize=True)
    else:
        im.save(dst)
    return True, f"{w}x{h} -> {im.size[0]}x{im.size[1]}"


def do_audio(src, dst, transform, ffmpeg):
    if not ffmpeg:
        return False, "no_ffmpeg"
    lufs = float(transform.get("lufs") or -16)
    tp = float(transform.get("tp") or -1.5)
    sr = int(transform.get("sr") or 48000)
    pitch = float(transform.get("pitch") or 0)  # 百分比，如 6 = 升 6%
    chain = [f"loudnorm=I={lufs}:TP={tp}:LRA=11"]
    if pitch:
        r = 1.0 + pitch / 100.0
        chain.insert(0, f"asetrate={sr}*{r:.4f},aresample={sr},atempo={1.0/r:.4f}")
    chain.append(f"aresample={sr}")
    af = ",".join(chain)
    ext = os.path.splitext(dst)[1].lower()
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if ext == ".ogg":
        codec = ["-c:a", "libvorbis", "-q:a", "5"]
    elif ext == ".mp3":
        codec = ["-c:a", "libmp3lame", "-q:a", "4"]
    elif ext == ".wav":
        codec = ["-c:a", "pcm_s16le"]
    else:
        codec = ["-c:a", "libvorbis", "-q:a", "5"]
    cmd = [ffmpeg, "-y", "-v", "error", "-i", src, "-af", af] + codec + [dst]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return False, (r.stderr or "").strip()[:200]
    return True, f"lufs={lufs} sr={sr}" + (f" pitch={pitch:+.0f}%" if pitch else "")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="打包本机素材进项目")
    ap.add_argument("--project", help="项目根目录（vendor_local/ 会建在这里）")
    ap.add_argument("--manifest", help="清单 JSON 路径")
    ap.add_argument("--budget-mb", type=float, default=300.0, help="体积预算（MB），超了会报")
    ap.add_argument("--zip", action="store_true", help="打包成 vendor_local.zip")
    ap.add_argument("--dry-run", action="store_true", help="只报告，不写文件")
    ap.add_argument("--allow-raw-copy", action="store_true", help="允许不改就直接搬（违反复用规则）")
    ap.add_argument("--list-ops", action="store_true", help="列出支持的 op")
    args = ap.parse_args()

    if args.list_ops:
        say("op           说明")
        say("copy         原样复制（图像/音频/模型会警告：复用必须改）")
        say("copy_mark    原样复制 + 标记 delta_note（占位/参考用）")
        say("image_resize 缩放+转格式  transform: max_w max_h format quality")
        say("audio_norm   响度归一+重采样+变调  transform: lufs tp sr out_format pitch")
        return 0

    if not args.project or not args.manifest:
        ap.error("需要 --project 和 --manifest")

    project = os.path.abspath(os.path.expanduser(args.project))
    outroot = os.path.join(project, "vendor_local")
    os.makedirs(outroot, exist_ok=True)

    with open(args.manifest, encoding="utf-8") as f:
        spec = json.load(f)
    items = spec.get("items") or []
    if not items:
        say("清单里没有 items")
        return 2

    ffmpeg = find_ffmpeg()
    say(f"project   {project}")
    say(f"ffmpeg    {ffmpeg or '未找到（音频将降级为复制）'}")
    say(f"PIL       {PIL_VERSION if HAS_PIL else '缺失'}")
    say("")

    records, seen_sha, skipped, failed = [], {}, [], []
    total_bytes = 0
    t0 = time.time()

    for idx, item in enumerate(items, 1):
        op = item.get("op") or "copy"
        transform = item.get("transform") or {}
        dst_sub = (item.get("as") or "").strip("/\\")
        single = os.path.isfile(os.path.expanduser(item["src"]))
        srcs = expand_sources(item)
        say(f"[{idx}/{len(items)}] {op:12s} {item['src']}  -> {dst_sub or '.'}  ({len(srcs)} 个)")

        for abs_src, rel in srcs:
            ext = os.path.splitext(abs_src)[1].lower()
            if op in ("copy", "copy_mark"):
                if ext in RAW_WARN_EXT and not args.allow_raw_copy and op == "copy":
                    say(f"    ! 直搬未改: {rel}  —— 复用规则要求至少 2 处实质改动（用 --allow-raw-copy 可强制）")
            if op == "image_resize" and ext not in IMAGE_EXT:
                skipped.append((abs_src, "不是图片"))
                continue
            if op == "audio_norm" and ext not in AUDIO_EXT:
                skipped.append((abs_src, "不是音频"))
                continue

            try:
                digest = sha256(abs_src)
            except OSError as e:
                failed.append((abs_src, f"读不到: {e}"))
                continue
            if digest in seen_sha:
                skipped.append((abs_src, f"重复内容(与 {seen_sha[digest]} 同)"))
                continue
            seen_sha[digest] = rel

            out_ext = pick_out_ext(abs_src, transform, op)
            as_is_file = single and os.path.splitext(dst_sub)[1] != ""
            if op in ("copy", "copy_mark"):
                name = os.path.basename(rel)
            else:
                name = os.path.splitext(os.path.basename(rel))[0] + out_ext
            if as_is_file:
                # 单文件源 + as 带扩展名 → as 就是目标文件路径
                dst = os.path.join(outroot, os.path.dirname(dst_sub), os.path.splitext(os.path.basename(dst_sub))[0] + out_ext)
            elif dst_sub:
                dst = os.path.join(outroot, dst_sub, name)
            else:
                dst = os.path.join(outroot, name)
            dst = os.path.abspath(dst)
            if os.path.isdir(abs_src):
                skipped.append((abs_src, "目录"))
                continue

            src_bytes = os.path.getsize(abs_src)
            note = ""
            ok = True
            if args.dry_run:
                dst_bytes = src_bytes
                note = "dry-run"
            else:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                if op == "image_resize":
                    ok, note = do_image(abs_src, dst, transform)
                elif op == "audio_norm":
                    ok, note = do_audio(abs_src, dst, transform, ffmpeg)
                    if not ok and note == "no_ffmpeg":
                        shutil.copy2(abs_src, dst)
                        ok, note = True, "降级复制(无ffmpeg)"
                else:
                    shutil.copy2(abs_src, dst)
                if not ok:
                    failed.append((abs_src, note))
                    continue
                dst_bytes = os.path.getsize(dst)

            total_bytes += dst_bytes
            records.append({
                "src": abs_src.replace("\\", "/"),
                "dst": os.path.relpath(dst, project).replace("\\", "/"),
                "op": op,
                "transform": transform or None,
                "src_bytes": src_bytes,
                "dst_bytes": dst_bytes,
                "sha256": digest,
                "note": note,
                "delta_note": (item.get("delta_note") or ("copy_mark: 仅占位/参考" if op == "copy_mark" else "")),
            })

    # 写 manifest + provenance
    manifest = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "project": project.replace("\\", "/"),
        "item_count": len(items),
        "file_count": len(records),
        "total_bytes": total_bytes,
        "total_human": human(total_bytes),
        "budget_mb": args.budget_mb,
        "files": records,
        "skipped": [{"src": s.replace("\\", "/"), "why": w} for s, w in skipped],
        "failed": [{"src": s.replace("\\", "/"), "why": w} for s, w in failed],
    }
    if not args.dry_run:
        with open(os.path.join(outroot, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        prov_path = os.path.join(project, "provenance.json")
        prov = {"assets": []}
        if os.path.isfile(prov_path):
            try:
                with open(prov_path, encoding="utf-8") as f:
                    prov = json.load(f) or {"assets": []}
            except Exception:
                prov = {"assets": []}
        prov.setdefault("assets", [])
        known = {(a.get("sha256"), a.get("dst")) for a in prov["assets"]}
        for r in records:
            if (r["sha256"], r["dst"]) in known:
                continue
            prov["assets"].append({
                "dst": r["dst"],
                "origin": r["src"],
                "origin_kind": "local_machine",
                "license": r.get("license") or "本机素材（发布前自查授权）",
                "transform": r["op"],
                "params": r["transform"],
                "delta": r.get("delta_note") or r.get("note") or r["op"],
                "sha256": r["sha256"],
            })
        with open(prov_path, "w", encoding="utf-8") as f:
            json.dump(prov, f, ensure_ascii=False, indent=2)

    if args.zip and not args.dry_run:
        zpath = os.path.join(project, "vendor_local.zip")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for r in records:
                z.write(os.path.join(project, r["dst"]), r["dst"])
        say(f"\nzip       {zpath}  {human(os.path.getsize(zpath))}")

    # 报告
    say("")
    say(f"完成       {len(records)} 个文件 / {human(total_bytes)} / {time.time()-t0:.1f}s")
    if skipped:
        say(f"跳过       {len(skipped)}（重复/类型不符）")
        for s, w in skipped[:5]:
            say(f"           - {os.path.basename(s)}: {w}")
    if failed:
        say(f"失败       {len(failed)}")
        for s, w in failed[:10]:
            say(f"           ! {os.path.basename(s)}: {w}")
    over = total_bytes / (1024 * 1024) - args.budget_mb
    if over > 0:
        say(f"超预算     {over:.1f}MB（预算 {args.budget_mb}MB）— 按下面清单砍：")
        for r in sorted(records, key=lambda x: -x["dst_bytes"])[:8]:
            say(f"           {human(r['dst_bytes']):>9}  {r['dst']}")
    else:
        say(f"预算       剩余 {args.budget_mb - total_bytes/(1024*1024):.1f}MB")
    if not args.dry_run:
        say(f"台账       {os.path.join(outroot,'manifest.json')}")
        say(f"来源       {os.path.join(project,'provenance.json')}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
