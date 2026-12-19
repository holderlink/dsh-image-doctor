#!/usr/bin/env python3
"""Image asset checks for DSH: real alpha, baked checkerboard, solid background."""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image


def _border(arr, width=12):
    h, w = arr.shape[:2]
    parts = [arr[:width, :], arr[-width:, :], arr[:, :width], arr[:, -width:]]
    return np.concatenate([p.reshape(-1, arr.shape[2]) for p in parts], axis=0)


def inspect(path):
    im = Image.open(path)
    fmt = (im.format or "").upper()
    mode = im.mode
    has_alpha = "A" in im.getbands() or "transparency" in im.info
    rgba = np.array(im.convert("RGBA"))
    rgb = rgba[..., :3].astype(np.float32)
    alpha = rgba[..., 3]
    h, w = alpha.shape
    total = h * w

    report = {
        "path": os.path.abspath(path),
        "format": fmt,
        "mode": mode,
        "width": w,
        "height": h,
        "file_size": os.path.getsize(path),
        "alpha": {"present": bool(has_alpha)},
        "background": {},
        "issues": [],
    }

    if has_alpha:
        report["alpha"].update(
            {
                "min": int(alpha.min()),
                "max": int(alpha.max()),
                "transparent_ratio": round(float((alpha == 0).sum()) / total, 4),
                "partial_ratio": round(float(((alpha > 0) & (alpha < 255)).sum()) / total, 4),
                "corner_alpha": [int(alpha[0, 0]), int(alpha[0, -1]), int(alpha[-1, 0]), int(alpha[-1, -1])],
            }
        )
        if alpha.min() > 0:
            report["issues"].append("有 alpha 通道，但没有一个透明像素；这是假透明。")

    b = _border(rgb, 12).reshape(-1, 3)
    mx = b.max(axis=1)
    mn = b.min(axis=1)
    sat = mx - mn
    neutral = sat < 16
    neutral_ratio = float(neutral.mean())
    bright = mx > 180
    dark = mx < 80
    bright_ratio = float((neutral & bright).mean())
    dark_ratio = float((neutral & dark).mean())

    gray = b.mean(axis=1)
    transitions = float((np.abs(np.diff(gray)) > 18).mean()) if len(gray) > 1 else 0.0
    # histogram peaks for the two-tone checker background
    light_hist = np.histogram(gray[bright], bins=32, range=(180, 256))[0] if bright.any() else np.array([])
    two_light_peaks = 0
    if light_hist.size:
        two_light_peaks = int((light_hist > max(10, len(gray) * 0.002)).sum())

    kind = "unknown"
    if has_alpha and report["alpha"]["transparent_ratio"] > 0.01:
        kind = "transparent"
    elif neutral_ratio > 0.60 and transitions > 0.045 and two_light_peaks >= 2:
        kind = "baked_checker"
    elif neutral_ratio > 0.75 and bright_ratio > 0.55 and transitions <= 0.045:
        kind = "solid_white"
    elif neutral_ratio > 0.65 and dark_ratio > 0.45 and transitions <= 0.045:
        kind = "solid_dark"
    report["background"] = {
        "kind": kind,
        "border_neutral_ratio": round(neutral_ratio, 4),
        "border_bright_neutral_ratio": round(bright_ratio, 4),
        "border_dark_neutral_ratio": round(dark_ratio, 4),
        "border_transition_ratio": round(transitions, 4),
        "light_histogram_peaks": two_light_peaks,
    }

    if kind == "transparent":
        if report["alpha"]["transparent_ratio"] < 0.02:
            report["issues"].append("透明区域很少，人物边缘可能没抠干净。")
    elif kind == "baked_checker":
        report["issues"].append("背景疑似烘焙的棋盘格；它不是透明通道，白衣服会和格子粘在一起。")
    elif kind == "solid_white":
        report["issues"].append("背景是纯白；白围裙/白袜可能和背景融合。")
    elif kind == "solid_dark":
        report["issues"].append("背景是深色纯色；需要先抠图再当透明素材。")
    else:
        report["issues"].append("没识别出透明背景；需要人工确认是否抠干净。")

    if report["issues"]:
        report["verdict"] = "warn"
    else:
        report["verdict"] = "ok"
    return report


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        r = inspect(args.path)
    except Exception as e:
        print(f"image_doctor: {type(e).__name__}: {e}", file=sys.stderr)
        raise SystemExit(2)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return
    b = r["background"]
    print(f"文件：{r['path']}")
    print(f"格式：{r['format']} {r['width']}x{r['height']}，{r['mode']}，{r['file_size']} 字节")
    print(f"透明通道：{'有' if r['alpha']['present'] else '无'}"
          + (f"，透明像素 {r['alpha'].get('transparent_ratio', 0):.1%}" if r['alpha']['present'] else ""))
    names = {
        "transparent": "真透明",
        "baked_checker": "疑似烘焙棋盘格",
        "solid_white": "纯白背景",
        "solid_dark": "深色纯色背景",
        "unknown": "未识别背景",
    }
    print(f"背景判断：{names.get(b['kind'], b['kind'])}")
    for i in r["issues"]:
        print(f"- {i}")


if __name__ == "__main__":
    main()
