"""
Home geometry analyzer/rebuilder (no neural networks).

Algorithm overview:
1) Read image (RGBA) with Pillow.
2) Color quantization by nearest-prototype (Euclidean distance in RGB) to split pixels
   into semantic classes: background yellow, facade gray, roof green, white, brown lines, black.
   This is a deterministic, explainable method (no ML model training).
3) Extract connected components (4-connectivity) inside "core" masks (distance<threshold) to
   isolate objects (facade, door, circle, windows).
4) Convert connected components to geometric primitives:
   - rectangles: bbox -> (x, y, w, h)
   - triangle: roof core -> apex (min y) + base endpoints (min/max x at max y)
   - circle: attic white component bbox -> center + radius estimate
   - lines: in each window, detect dominant vertical/horizontal brown runs (max histogram bin)
5) Rebuild a new image from the geometric model:
   - Door moved horizontally to facade center (same y)
   - Windows moved horizontally to left/right of door with a fixed gap (default 10px),
     preserving their y and internal line offsets.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
from collections import deque
import json
import argparse

import numpy as np
from PIL import Image, ImageDraw


RGB = Tuple[int, int, int]
BBox = Tuple[int, int, int, int]  # (x0,y0,x1,y1) inclusive


PROTOTYPES: Dict[str, np.ndarray] = {
    "yellow": np.array([255, 242,   0], dtype=np.int32),
    "gray":   np.array([195, 195, 195], dtype=np.int32),
    "green":  np.array([ 34, 177,  76], dtype=np.int32),
    "white":  np.array([255, 255, 255], dtype=np.int32),
    "brown":  np.array([185, 122,  87], dtype=np.int32),
    "black":  np.array([  0,   0,   0], dtype=np.int32),
}

RGBA_COLORS = {
    "white":  (255, 255, 255, 255),
    "yellow": (255, 242,   0, 255),
    "gray":   (195, 195, 195, 255),
    "green":  ( 34, 177,  76, 255),
    "brown":  (185, 122,  87, 255),
    "black":  (  0,   0,   0, 255),
}


def connected_components(mask: np.ndarray) -> List[Dict]:
    """4-connected components with bbox and area."""
    h, w = mask.shape
    visited = np.zeros_like(mask, dtype=bool)
    comps = []
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not visited[y, x]:
                q = deque([(y, x)])
                visited[y, x] = True
                minx = maxx = x
                miny = maxy = y
                area = 0
                while q:
                    cy, cx = q.popleft()
                    area += 1
                    minx = min(minx, cx); maxx = max(maxx, cx)
                    miny = min(miny, cy); maxy = max(maxy, cy)
                    for ny, nx in ((cy-1, cx), (cy+1, cx), (cy, cx-1), (cy, cx+1)):
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                            visited[ny, nx] = True
                            q.append((ny, nx))
                comps.append({"bbox": (minx, miny, maxx, maxy), "area": area})
    comps.sort(key=lambda c: c["area"], reverse=True)
    return comps


@dataclass
class Model:
    width: int
    height: int
    background: Dict
    facade_bbox: BBox
    roof_vertices: List[Tuple[int, int]]
    circle_center: Tuple[float, float]
    circle_radius: float
    door_bbox: BBox
    handle_bbox: BBox
    window_bboxes: List[BBox]
    window_lines: List[List[Dict]]  # per window: list of line dicts

    def to_dict(self) -> Dict:
        return {
            "image": {"width": self.width, "height": self.height,
                      "origin": "top-left", "x_axis": "right", "y_axis": "down"},
            "background": self.background,
            "facade": {"type": "rectangle", "bbox": self.facade_bbox, "fill": "gray"},
            "roof": {"type": "triangle", "vertices": self.roof_vertices, "fill": "green"},
            "attic_window": {"type": "circle", "center": self.circle_center,
                             "radius": self.circle_radius, "fill": "white", "stroke": "black"},
            "door": {"type": "rectangle", "bbox": self.door_bbox, "fill": "white"},
            "door_handle": {"type": "rectangle", "bbox": self.handle_bbox, "fill": "black"},
            "windows": [
                {"type": "rectangle", "bbox": bb, "fill": "white", "lines": lines}
                for bb, lines in zip(self.window_bboxes, self.window_lines)
            ]
        }


def analyze(image_path: str) -> Model:
    img = Image.open(image_path).convert("RGBA")
    w, h = img.size
    rgb = np.array(img)[:, :, :3].astype(np.int32)

    proto_names = list(PROTOTYPES.keys())
    proto_vals = np.stack([PROTOTYPES[n] for n in proto_names], axis=0)

    pixels = rgb.reshape(-1, 3)
    dists = ((pixels[:, None, :] - proto_vals[None, :, :]) ** 2).sum(axis=2)
    labels = dists.argmin(axis=1).reshape(h, w)

    def dist_to(name: str) -> np.ndarray:
        idx = proto_names.index(name)
        return np.sqrt(dists[:, idx]).reshape(h, w)

    # Background area (yellow) is a rectangle leaving a 1px white border left/right/bottom.
    background = {"type": "rectangle", "x": 1, "y": 0, "width": w - 2, "height": h - 1, "fill": "yellow"}

    # Facade bbox = largest gray component in core mask
    core_gray = dist_to("gray") < 30
    facade_bbox = connected_components(core_gray)[0]["bbox"]

    # Roof triangle from core green: apex at min y, base endpoints at max y.
    core_green = dist_to("green") < 30
    ys, xs = np.where(core_green)
    apex_y = int(ys.min())
    apex_x = int(round(xs[ys == apex_y].mean()))
    base_y = int(ys.max())
    base_xs = xs[ys == base_y]
    roof_vertices = [(int(base_xs.min()), base_y), (apex_x, apex_y), (int(base_xs.max()), base_y)]

    # White components: door + circle + window panes
    core_white = dist_to("white") < 30
    white_comps = connected_components(core_white)

    # Circle component: small-ish white component above facade
    circle_bbox = None
    for c in white_comps:
        x0, y0, x1, y1 = c["bbox"]
        if c["area"] < 1000 and y1 < facade_bbox[1] and x0 > 80 and x1 < (w - 80):
            circle_bbox = c["bbox"]
            break
    if circle_bbox is None:
        raise RuntimeError("Failed to detect attic circle.")

    cx = (circle_bbox[0] + circle_bbox[2]) / 2.0
    cy = (circle_bbox[1] + circle_bbox[3]) / 2.0
    r = ((circle_bbox[2] - circle_bbox[0] + 1) + (circle_bbox[3] - circle_bbox[1] + 1)) / 4.0

    # Door: largest white component inside facade
    door_bbox = None
    for c in white_comps:
        x0, y0, x1, y1 = c["bbox"]
        if c["area"] > 1000 and y0 >= facade_bbox[1] and y1 <= facade_bbox[3]:
            door_bbox = c["bbox"]
            break
    if door_bbox is None:
        raise RuntimeError("Failed to detect door.")

    # Handle: small black component inside door
    core_black = dist_to("black") < 40
    black_comps = connected_components(core_black)
    handle_bbox = None
    dx0, dy0, dx1, dy1 = door_bbox
    for c in black_comps:
        x0, y0, x1, y1 = c["bbox"]
        if dx0 <= x0 <= dx1 and dy0 <= y0 <= dy1 and (x1 - x0 + 1) <= 10 and (y1 - y0 + 1) <= 10:
            handle_bbox = c["bbox"]
            break
    if handle_bbox is None:
        raise RuntimeError("Failed to detect door handle.")

    # Windows: big brown components (area>=40), then expand bbox by union with nearby white/brown pixels.
    core_brown = dist_to("brown") < 40
    brown_comps = connected_components(core_brown)
    big_brown = [c for c in brown_comps if c["area"] >= 40]
    if len(big_brown) < 2:
        raise RuntimeError("Failed to detect two windows (brown components).")

    def union_bbox_around(seed_bbox: BBox, margin: int = 10) -> BBox:
        x0, y0, x1, y1 = seed_bbox
        X0 = max(x0 - margin, 0); Y0 = max(y0 - margin, 0)
        X1 = min(x1 + margin, w - 1); Y1 = min(y1 + margin, h - 1)
        allowed = {proto_names.index("white"), proto_names.index("brown")}
        region = labels[Y0:Y1+1, X0:X1+1]
        mask = np.isin(region, list(allowed))
        ys, xs = np.where(mask)
        return (X0 + int(xs.min()), Y0 + int(ys.min()), X0 + int(xs.max()), Y0 + int(ys.max()))

    window_bboxes = sorted([union_bbox_around(c["bbox"]) for c in big_brown], key=lambda b: b[0])[:2]

    # Lines in windows: dominant interior vertical + horizontal brown runs (histogram peaks)
    def detect_lines(win_bbox: BBox) -> List[Dict]:
        x0, y0, x1, y1 = win_bbox
        region = labels[y0:y1+1, x0:x1+1]
        brown_idx = proto_names.index("brown")
        mask = (region == brown_idx)
        ys, xs = np.where(mask)
        if len(xs) == 0:
            return []
        x_counts = np.bincount(xs, minlength=region.shape[1])
        y_counts = np.bincount(ys, minlength=region.shape[0])

        border_x = {0, region.shape[1] - 1}
        vx = None
        for x in np.argsort(-x_counts):
            if x_counts[x] == 0: break
            if x not in border_x:
                vx = int(x); break
        if vx is None:
            vx = int(np.argmax(x_counts))
        vy = ys[xs == vx]
        vline = {"type": "segment", "orientation": "vertical", "x": x0 + vx,
                 "y0": y0 + int(vy.min()), "y1": y0 + int(vy.max()), "color": "brown"}

        border_y = {0, region.shape[0] - 1}
        hy = None
        for y in np.argsort(-y_counts):
            if y_counts[y] == 0: break
            if y not in border_y:
                hy = int(y); break
        if hy is None:
            hy = int(np.argmax(y_counts))
        hx = xs[ys == hy]
        hline = {"type": "segment", "orientation": "horizontal", "y": y0 + hy,
                 "x0": x0 + int(hx.min()), "x1": x0 + int(hx.max()), "color": "brown"}

        return [hline, vline]

    window_lines = [detect_lines(bb) for bb in window_bboxes]

    return Model(
        width=w, height=h,
        background=background,
        facade_bbox=facade_bbox,
        roof_vertices=roof_vertices,
        circle_center=(cx, cy),
        circle_radius=r,
        door_bbox=door_bbox,
        handle_bbox=handle_bbox,
        window_bboxes=window_bboxes,
        window_lines=window_lines
    )


def render(model: Model, out_path: str,
           door_bbox_override: Optional[BBox] = None,
           window_bboxes_override: Optional[List[BBox]] = None) -> None:
    w, h = model.width, model.height
    canvas = Image.new("RGBA", (w, h), RGBA_COLORS["white"])
    draw = ImageDraw.Draw(canvas)

    bg = model.background
    draw.rectangle([bg["x"], bg["y"], bg["x"] + bg["width"] - 1, bg["y"] + bg["height"] - 1],
                   fill=RGBA_COLORS["yellow"])

    # facade + roof
    x0, y0, x1, y1 = model.facade_bbox
    draw.rectangle([x0, y0, x1, y1], fill=RGBA_COLORS["gray"])
    draw.polygon(model.roof_vertices, fill=RGBA_COLORS["green"])

    # circle with outline
    cx, cy = model.circle_center
    r = model.circle_radius
    draw.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], outline=RGBA_COLORS["black"], width=2)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RGBA_COLORS["white"])

    # windows
    win_bbs = model.window_bboxes if window_bboxes_override is None else window_bboxes_override
    for i, (orig_bb, new_bb) in enumerate(zip(model.window_bboxes, win_bbs)):
        ox0, oy0, _, _ = orig_bb
        nx0, ny0, _, _ = new_bb
        dx = nx0 - ox0
        dy = ny0 - oy0

        draw.rectangle(list(new_bb), fill=RGBA_COLORS["white"])
        for ln in model.window_lines[i]:
            if ln["orientation"] == "horizontal":
                y = ln["y"] + dy
                draw.line([(ln["x0"] + dx, y), (ln["x1"] + dx, y)], fill=RGBA_COLORS["brown"], width=2)
            else:
                x = ln["x"] + dx
                draw.line([(x, ln["y0"] + dy), (x, ln["y1"] + dy)], fill=RGBA_COLORS["brown"], width=2)

    # door + handle
    door_bb = model.door_bbox if door_bbox_override is None else door_bbox_override
    draw.rectangle(list(door_bb), fill=RGBA_COLORS["white"])
    ox0, oy0, _, _ = model.door_bbox
    nx0, ny0, _, _ = door_bb
    dx = nx0 - ox0
    dy = ny0 - oy0
    hx0, hy0, hx1, hy1 = model.handle_bbox
    draw.rectangle([hx0 + dx, hy0 + dy, hx1 + dx, hy1 + dy], fill=RGBA_COLORS["black"])

    canvas.save(out_path)


def rebuild_centered(image_path: str, out_path: str, gap: int = 10, model_out: Optional[str] = None) -> Model:
    model = analyze(image_path)

    fx0, _, fx1, _ = model.facade_bbox
    facade_center = fx0 + (fx1 - fx0) / 2.0

    dx0, dy0, dx1, dy1 = model.door_bbox
    door_w = dx1 - dx0 + 1
    door_new_x0 = int(round(facade_center - door_w / 2))
    door_new_bb = (door_new_x0, dy0, door_new_x0 + door_w - 1, dy1)

    (lw0, ly0, lw1, ly1), (rw0, ry0, rw1, ry1) = model.window_bboxes
    win_w = lw1 - lw0 + 1

    left_new_x1 = door_new_bb[0] - gap - 1
    left_new_x0 = left_new_x1 - win_w + 1
    right_new_x0 = door_new_bb[2] + gap + 1
    right_new_x1 = right_new_x0 + win_w - 1

    left_new_bb = (left_new_x0, ly0, left_new_x1, ly1)
    right_new_bb = (right_new_x0, ry0, right_new_x1, ry1)

    render(model, out_path, door_bbox_override=door_new_bb, window_bboxes_override=[left_new_bb, right_new_bb])

    if model_out:
        with open(model_out, "w", encoding="utf-8") as f:
            json.dump(model.to_dict(), f, ensure_ascii=False, indent=2)

    return model


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    p_an = sub.add_parser("analyze", help="Extract geometric model from Home.png")
    p_an.add_argument("image", help="Path to Home.png")
    p_an.add_argument("--out", default="home_model.json", help="Output JSON model")

    p_rb = sub.add_parser("rebuild", help="Build Home1.png with centered door and shifted windows")
    p_rb.add_argument("image", help="Path to Home.png")
    p_rb.add_argument("--out", default="Home1.png", help="Output image path")
    p_rb.add_argument("--gap", type=int, default=10, help="Gap in pixels between door and each window")
    p_rb.add_argument("--model-out", default=None, help="Optional: save extracted model as JSON")

    args = p.parse_args()

    if args.cmd == "analyze":
        m = analyze(args.image)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(m.to_dict(), f, ensure_ascii=False, indent=2)
        print(f"Saved model to {args.out}")
    else:
        rebuild_centered(args.image, args.out, gap=args.gap, model_out=args.model_out)
        print(f"Saved rebuilt image to {args.out}")


if __name__ == "__main__":
    main()
