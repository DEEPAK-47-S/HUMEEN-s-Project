#!/usr/bin/env python3
"""
HUMEEN logo reveal animation renderer.
Pure PIL/numpy compositor - deterministic keyframe animation, no browser needed.
"""
import sys, os
import numpy as np
from PIL import Image

WORK = os.path.dirname(os.path.abspath(__file__)) + "/work"
BG_COLOR = (0, 2, 213)

# ---- source-space layout (coordinates in the original 681x585 logo image) ----
ASSETS = {
    "circle":      {"file": "circle.png",      "pos": (176, 20)},
    "main_symbol": {"file": "main_symbol.png", "pos": (178, 53)},
    "wordmark":    {"file": "wordmark.png",    "pos": (24, 433)},
    "green_dot":   {"file": "green_dot.png",   "pos": (629, 521)},
}
GROUP_CENTER_SRC = (344.0, 288.5)   # center of overall logo bbox (x:30-658, y:26-551)
LOGO_SRC_WIDTH = 628.0              # overall logo bbox width in source px
LOGO_WIDTH_FRACTION = 0.40          # fraction of video width the logo should occupy

# ---- load assets once ----
_assets_cache = {}
def load_asset(name):
    if name not in _assets_cache:
        im = Image.open(f"{WORK}/{name}.png").convert("RGBA")
        arr = np.array(im)
        _assets_cache[name] = arr
    return _assets_cache[name]

# ---- easing functions ----
def clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)

def ease_out_cubic(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3

def ease_in_out_cubic(t):
    t = clamp01(t)
    return 4 * t ** 3 if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2

def ease_out_back(t, overshoot=1.25):
    t = clamp01(t)
    c1 = overshoot
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2

def reveal_increasing(coord_norm, progress, feather):
    # revealed region grows left/top -> right/bottom; guaranteed fully hidden at
    # progress=0 and fully revealed at progress=1 across the whole coord range.
    eff_p = progress * (1 + feather) - feather / 2
    edge = eff_p
    a = (edge - coord_norm) / max(feather, 1e-6) + 0.5
    return np.clip(a, 0.0, 1.0)

def reveal_bottom_up(coord_norm, progress, feather):
    # revealed region grows bottom -> top; same full-hide/full-reveal guarantee.
    eff_p = progress * (1 + feather) - feather / 2
    edge = 1 - eff_p
    a = (coord_norm - edge) / max(feather, 1e-6) + 0.5
    return np.clip(a, 0.0, 1.0)

# ---- per-element reveal mask builders ----
def reveal_mask_vertical_bottom_up(h, w, progress, feather=0.18):
    y_norm = np.linspace(0, 1, h).reshape(h, 1)
    mask = reveal_bottom_up(y_norm, progress, feather)
    return np.repeat(mask, w, axis=1)

def reveal_mask_horizontal_left_right(h, w, progress, feather=0.06):
    x_norm = np.linspace(0, 1, w).reshape(1, w)
    mask = reveal_increasing(x_norm, progress, feather)
    return np.repeat(mask, h, axis=0)

# ---- scene timing (seconds) ----
T_SYMBOL_START, T_SYMBOL_END = 0.40, 0.95
T_CIRCLE_START, T_CIRCLE_END = 1.00, 1.30
T_WORDMARK_START, T_WORDMARK_END = 1.60, 2.45
T_DOT_START, T_DOT_END = 2.45, 2.70
T_SETTLE_UP_START, T_SETTLE_UP_END = 2.70, 2.95
T_SETTLE_DOWN_START, T_SETTLE_DOWN_END = 2.95, 3.40

def group_scale_at(t):
    if t < T_SETTLE_UP_START:
        return 1.0
    if t < T_SETTLE_UP_END:
        p = (t - T_SETTLE_UP_START) / (T_SETTLE_UP_END - T_SETTLE_UP_START)
        return 1.0 + 0.02 * ease_out_cubic(p)
    if t < T_SETTLE_DOWN_END:
        p = (t - T_SETTLE_DOWN_START) / (T_SETTLE_DOWN_END - T_SETTLE_DOWN_START)
        return 1.02 - 0.02 * ease_in_out_cubic(p)
    return 1.0

def render_frame(t, W, H):
    canvas = np.zeros((H, W, 3), dtype=np.uint8)
    canvas[:, :] = BG_COLOR

    eff_base_scale = (W * LOGO_WIDTH_FRACTION) / LOGO_SRC_WIDTH
    g_scale = group_scale_at(t)
    eff_scale = eff_base_scale * g_scale
    cx_src, cy_src = GROUP_CENTER_SRC
    cx_dst, cy_dst = W / 2.0, H / 2.0

    def src_to_dst(sx, sy):
        return ((sx - cx_src) * eff_scale + cx_dst, (sy - cy_src) * eff_scale + cy_dst)

    draw_list = []  # (dst_x, dst_y, dst_w, dst_h, color, alpha_native(h,w))

    # ---- main_symbol ----
    if t >= T_SYMBOL_START:
        arr = load_asset("main_symbol")
        h, w = arr.shape[0], arr.shape[1]
        p = clamp01((t - T_SYMBOL_START) / (T_SYMBOL_END - T_SYMBOL_START))
        local_scale = 0.94 + 0.06 * ease_out_cubic(p)
        translate_y_src = 26.0 * (1 - ease_out_cubic(p))
        reveal_p = ease_in_out_cubic(p)
        mask = reveal_mask_vertical_bottom_up(h, w, reveal_p)
        alpha = (arr[..., 3].astype(np.float32) * mask).astype(np.uint8)
        pos = ASSETS["main_symbol"]["pos"]
        cx = pos[0] + w / 2.0
        cy = pos[1] + translate_y_src + h / 2.0
        dcx, dcy = src_to_dst(cx, cy)
        dw = w * local_scale * eff_scale
        dh = h * local_scale * eff_scale
        draw_list.append((dcx - dw / 2, dcy - dh / 2, dw, dh, arr[0, 0, :3], alpha))

    # ---- circle ----
    if t >= T_CIRCLE_START:
        arr = load_asset("circle")
        h, w = arr.shape[0], arr.shape[1]
        p = clamp01((t - T_CIRCLE_START) / (T_CIRCLE_END - T_CIRCLE_START))
        local_scale = max(ease_out_back(p), 0.001)
        alpha = arr[..., 3]
        pos = ASSETS["circle"]["pos"]
        cx = pos[0] + w / 2.0
        cy = pos[1] + h / 2.0
        dcx, dcy = src_to_dst(cx, cy)
        dw = w * local_scale * eff_scale
        dh = h * local_scale * eff_scale
        draw_list.append((dcx - dw / 2, dcy - dh / 2, dw, dh, arr[0, 0, :3], alpha))

    # ---- wordmark ----
    if t >= T_WORDMARK_START:
        arr = load_asset("wordmark")
        h, w = arr.shape[0], arr.shape[1]
        p = clamp01((t - T_WORDMARK_START) / (T_WORDMARK_END - T_WORDMARK_START))
        reveal_p = ease_in_out_cubic(p)
        mask = reveal_mask_horizontal_left_right(h, w, reveal_p)
        alpha = (arr[..., 3].astype(np.float32) * mask).astype(np.uint8)
        pos = ASSETS["wordmark"]["pos"]
        cx = pos[0] + w / 2.0
        cy = pos[1] + h / 2.0
        dcx, dcy = src_to_dst(cx, cy)
        dw = w * eff_scale
        dh = h * eff_scale
        draw_list.append((dcx - dw / 2, dcy - dh / 2, dw, dh, arr[0, 0, :3], alpha))

    # ---- green dot ----
    if t >= T_DOT_START:
        arr = load_asset("green_dot")
        h, w = arr.shape[0], arr.shape[1]
        p = clamp01((t - T_DOT_START) / (T_DOT_END - T_DOT_START))
        local_scale = max(ease_out_back(p, overshoot=1.4), 0.001)
        alpha = arr[..., 3]
        pos = ASSETS["green_dot"]["pos"]
        cx = pos[0] + w / 2.0
        cy = pos[1] + h / 2.0
        dcx, dcy = src_to_dst(cx, cy)
        dw = w * local_scale * eff_scale
        dh = h * local_scale * eff_scale
        draw_list.append((dcx - dw / 2, dcy - dh / 2, dw, dh, arr[0, 0, :3], alpha))

    out_img = Image.fromarray(canvas, "RGB").convert("RGBA")
    for (dx, dy, dw, dh, color, alpha_native) in draw_list:
        dw_i = max(1, int(round(dw)))
        dh_i = max(1, int(round(dh)))
        alpha_img = Image.fromarray(alpha_native, "L").resize((dw_i, dh_i), Image.LANCZOS)
        layer = Image.new("RGBA", (dw_i, dh_i), (int(color[0]), int(color[1]), int(color[2]), 0))
        layer.putalpha(alpha_img)
        out_img.alpha_composite(layer, (int(round(dx)), int(round(dy))))

    return out_img.convert("RGB")


def render_sequence(W, H, fps, duration, out_dir, start_frame=0, end_frame=None):
    os.makedirs(out_dir, exist_ok=True)
    total = int(round(duration * fps))
    if end_frame is None:
        end_frame = total
    for i in range(start_frame, end_frame):
        t = i / fps
        img = render_frame(t, W, H)
        img.save(f"{out_dir}/frame_{i:05d}.png")
    return total


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--W", type=int, default=1920)
    ap.add_argument("--H", type=int, default=1080)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--duration", type=float, default=4.0)
    ap.add_argument("--out", type=str, default=f"{WORK}/frames")
    args = ap.parse_args()
    n = render_sequence(args.W, args.H, args.fps, args.duration, args.out)
    print("rendered", n, "frames to", args.out)
