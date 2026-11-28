# -*- coding: utf-8 -*-
"""
game-forge · 建模质量检查（check_mesh）—— 在 Blender 里跑

用法：
  blender -b model.blend -P check_mesh.py -- [--min-tris 8000] [--texel-min 512] \
          [--json report.json] [--allow-primitive] [--ignore PREFIX]

判据见 references/70-quality.md §2：
  primitive_only / nonmanifold / uv / materials / texel / tris / ngons / scale

退出：Blender 里无法设退出码，改为在输出末尾打印 `CHECK_MESH: PASS|WARN|FAIL`，
      并（--json 时）把 verdict 写进文件。
"""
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


try:
    import bpy
except ImportError:
    print("必须用 Blender 运行：blender -b x.blend -P check_mesh.py -- ...")
    sys.exit(2)

PRIM_RE = re.compile(r"^(Cube|Sphere|Cylinder|Cone|Torus|Plane|Icosphere|Circle|Suzanne|Cylinder)(\.\d+)?$", re.I)


def argv():
    a = sys.argv
    if "--" in a:
        a = a[a.index("--") + 1:]
    else:
        a = []
    opts = {"min_tris": 0, "texel_min": 512, "json": None,
            "allow_primitive": False, "ignore": []}
    i = 0
    while i < len(a):
        k = a[i]
        if k == "--min-tris" and i + 1 < len(a):
            opts["min_tris"] = int(a[i + 1]); i += 2
        elif k == "--texel-min" and i + 1 < len(a):
            opts["texel_min"] = int(a[i + 1]); i += 2
        elif k == "--json" and i + 1 < len(a):
            opts["json"] = a[i + 1]; i += 2
        elif k == "--allow-primitive":
            opts["allow_primitive"] = True; i += 1
        elif k == "--ignore" and i + 1 < len(a):
            opts["ignore"].append(a[i + 1]); i += 2
        else:
            i += 1
    return opts


def tri_count(me):
    n = 0
    for p in me.polygons:
        n += max(1, p.loop_total - 2)
    return n


def ngons(me, limit=5):
    return sum(1 for p in me.polygons if p.loop_total > limit)


def nonmanifold_count(obj):
    import bmesh
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        n = 0
        for e in bm.edges:
            if len(e.link_faces) != 2:
                n += 1
        return n
    except Exception:
        return -1
    finally:
        bm.free()


def max_image_size(mat):
    best = 0
    if not mat or not getattr(mat, "use_nodes", True):
        return 0
    nt = getattr(mat, "node_tree", None)
    if nt is None:
        return 0
    for n in nt.nodes:
        if n.type == "TEX_IMAGE" and n.image:
            w, h = n.image.size
            best = max(best, int(w), int(h))
    return best


def has_image_tex(mat):
    if not mat or not getattr(mat, "use_nodes", True):
        return False
    nt = getattr(mat, "node_tree", None)
    if nt is None:
        return False
    return any(n.type == "TEX_IMAGE" and n.image for n in nt.nodes)


def analyze(obj, opts):
    me = obj.data
    tris = tri_count(me)
    dims = list(obj.dimensions)
    diag = max(1e-6, (dims[0] ** 2 + dims[1] ** 2 + dims[2] ** 2) ** 0.5)

    texels = 0
    for slot in obj.material_slots:
        texels = max(texels, max_image_size(slot.material))
    texel_density = texels / diag if texels else 0

    mats = [s.material.name if s.material else None for s in obj.material_slots]
    has_tex = any(has_image_tex(s.material) for s in obj.material_slots)

    r = {
        "name": obj.name,
        "type": obj.type,
        "verts": len(me.vertices),
        "faces": len(me.polygons),
        "tris": tris,
        "ngons_gt5": ngons(me),
        "nonmanifold_edges": nonmanifold_count(obj),
        "uv_layers": len(me.uv_layers),
        "materials": [m for m in mats if m],
        "has_image_texture": has_tex,
        "modifiers": [m.type for m in obj.modifiers],
        "scale": [round(v, 3) for v in obj.scale],
        "dims": [round(v, 3) for v in dims],
        "texel_density": round(texel_density, 1),
        "issues": [],
    }

    # 默认 primitive 未加工：名字是默认名 + 无修改器 + （无材质 或 无 UV）+ 面数很小
    if (PRIM_RE.match(obj.name) and not obj.modifiers and tris <= 4000
            and (not r["materials"] or r["uv_layers"] == 0)):
        r["issues"].append("primitive_only（默认 primitive 未加工，粗糙建模）")
    if r["nonmanifold_edges"] > 0 and r["materials"]:
        r["issues"].append("nonmanifold %d（破面，会漏光）" % r["nonmanifold_edges"])
    if r["uv_layers"] == 0 and r["materials"]:
        r["issues"].append("no_uv（有材质却无 UV，必然拉伸）")
    if not r["materials"] and tris > 0:
        r["issues"].append("no_material（裸 mesh）")
    if r["materials"] and not has_tex:
        r["issues"].append("no_texture（只有纯色，单色件可不计）")
    if texel_density and texel_density < opts["texel_min"] * 0.6:
        r["issues"].append("texel_密度 %.0fpx/m < %d（贴图被拉伸）"
                           % (texel_density, int(opts["texel_min"] * 0.6)))
    if r["faces"] and r["ngons_gt5"] / float(max(1, r["faces"])) > 0.08:
        r["issues"].append("ngons %d/%d > 8%%（细分/导出易崩）" % (r["ngons_gt5"], r["faces"]))
    if any(abs(s - 1.0) > 0.001 for s in r["scale"]):
        r["issues"].append("scale 未 apply %s" % r["scale"])
    return r


def main():
    opts = argv()
    objs = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        if any(o.name.startswith(p) for p in opts["ignore"]):
            continue
        try:
            objs.append(analyze(o, opts))
        except Exception as e:
            objs.append({"name": o.name, "issues": ["analyze_failed: %s" % e]})

    total_tris = sum(o.get("tris", 0) for o in objs)
    scene_issues = []
    if opts["min_tris"] and total_tris < opts["min_tris"]:
        scene_issues.append("scene_total_tris %d < %d（细节不足）" % (total_tris, opts["min_tris"]))

    prim_only = [o["name"] for o in objs if any(x.startswith("primitive_only") for x in o.get("issues", []))]
    if prim_only and not opts["allow_primitive"]:
        scene_issues.append("primitive_only: %s" % ", ".join(prim_only[:8]))

    hard = [o for o in objs if any(x.startswith(("primitive_only", "nonmanifold", "no_uv", "no_material"))
                                   for x in o.get("issues", []))]
    soft = [o for o in objs if o.get("issues") and o not in hard]

    verdict = "FAIL" if (hard or (scene_issues and not opts["allow_primitive"])) else ("WARN" if soft else "PASS")

    print("\n=== check_mesh · %s ===" % os.path.basename(bpy.data.filepath or "unsaved"))
    print("对象 %d · 三角 %d" % (len(objs), total_tris))
    for o in objs:
        if o.get("issues"):
            print("  [%s] %s  tris=%d uv=%d mat=%s"
                  % ("FAIL" if o in hard else "warn", o["name"],
                     o.get("tris", 0), o.get("uv_layers", 0), o.get("materials")))
            for i in o["issues"]:
                print("        - %s" % i)
    for s in scene_issues:
        print("  [SCENE] %s" % s)
    clean = [o for o in objs if not o.get("issues")]
    if clean:
        print("  无问题：%d 个（%s）" % (len(clean), ", ".join(o["name"] for o in clean[:6])))

    print("\nCHECK_MESH: %s" % verdict)

    if opts["json"]:
        with open(opts["json"], "w", encoding="utf-8") as f:
            json.dump({"verdict": verdict, "total_tris": total_tris,
                       "objects": objs, "scene_issues": scene_issues,
                       "options": opts}, f, ensure_ascii=False, indent=1)
        print("json → %s" % opts["json"])


main()
