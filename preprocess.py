"""
preprocess.py - turn a phone photo of a handwritten bill into clean ink images.

Pipeline:
    find_paper()   -> 4 corners of the paper in the full-size photo
    warp_paper()   -> straightened, cropped image of just the paper
    flatten_ink()  -> even lighting, plus a black/white ink version
    clean_ink()    -> remove paper edges, thumb and specks

Usage:
    python preprocess.py samples/bill1.jpg
"""
import os
import sys

import cv2
import numpy as np

# ---- Tunable settings (measured from the sample photo) ----
SCALE = 0.25          # detect the paper on a 4x smaller copy (faster, less noisy)
S_MAX = 32            # paper is nearly colorless: saturation below this
V_MIN = 180           # paper is bright: value above this
MARGIN_X = 0.01       # trim this fraction off left/right after warping
MARGIN_Y = 0.04       # trim this fraction off top/bottom after warping
EDGE_FRACTION = 0.25  # a blob this long along an image edge is paper edge, not ink
LINE_FRACTION = 0.25  # a straight segment this fraction of the page width is a ruled line


def _rectangularity_score(contour):
    """Big AND close to a rectangle scores high (paper beats hand or background)."""
    area = cv2.contourArea(contour)
    (_, _), (rw, rh), _ = cv2.minAreaRect(contour)
    if rw * rh == 0:
        return 0
    return area * (area / (rw * rh))


def _order_corners(pts):
    """Return corners as top-left, top-right, bottom-right, bottom-left."""
    pts = np.array(pts, dtype="float32")
    sums = pts.sum(axis=1)                # x + y
    diffs = np.diff(pts, axis=1).ravel()  # y - x
    return np.array([pts[np.argmin(sums)],
                     pts[np.argmin(diffs)],
                     pts[np.argmax(sums)],
                     pts[np.argmax(diffs)]], dtype="float32")


def find_paper(image):
    """Find the paper by color (pale + colorless). Returns 4 corners, full-res."""
    small = cv2.resize(image, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    _, sat, val = cv2.split(hsv)

    mask = ((sat < S_MAX) & (val > V_MIN)).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15)))

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        raise ValueError("No paper found - try adjusting S_MAX / V_MIN")

    best = max(contours, key=_rectangularity_score)
    hull = cv2.convexHull(best)
    box_small = cv2.boxPoints(cv2.minAreaRect(hull))
    return _order_corners(box_small / SCALE)   # back to full-res coordinates


def warp_paper(image, corners):
    """Stretch the 4 corners into a flat, upright rectangle."""
    tl, tr, br, bl = corners
    width = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
    height = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))

    dst = np.array([[0, 0], [width - 1, 0],
                    [width - 1, height - 1], [0, height - 1]], dtype="float32")
    matrix = cv2.getPerspectiveTransform(corners, dst)
    return cv2.warpPerspective(image, matrix, (width, height))


def flatten_ink(paper):
    """Remove uneven lighting. Returns (flat grayscale, binary black-on-white)."""
    gray = cv2.cvtColor(paper, cv2.COLOR_BGR2GRAY)
    width = gray.shape[1]

    # Kernel must be wider than a pen stroke, so scale it with the image
    k = max(15, (width // 50) | 1)          # "| 1" forces an odd number

    # Dilate erases thin dark strokes, leaving just the page's lighting
    background = cv2.dilate(gray, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    background = cv2.medianBlur(background, k)

    flat = cv2.divide(gray, background, scale=255)   # paper -> ~white, ink -> dark
    _, binary = cv2.threshold(flat, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return flat, binary

def remove_ruled_lines(binary):
    """
    Delete long straight lines at ANY angle (ruled paper, table borders).
    Returns (binary_without_lines, line_mask).
    """
    h, w = binary.shape
    ink = (binary == 0).astype(np.uint8) * 255      # ink = white, page = black

    segments = cv2.HoughLinesP(
        ink,
        rho=1,
        theta=np.pi / 360,                          # test angles in 0.5-degree steps
        threshold=int(0.10 * w),                    # votes needed, roughly the line length
        minLineLength=int(LINE_FRACTION * w),
        maxLineGap=int(0.03 * w),                   # bridge small breaks in a printed line
    )
    print("Ruled-line segments found:", 0 if segments is None else len(segments))

    # Draw each segment, slightly thicker than the printed line, onto a mask
    line_mask = np.zeros_like(ink)
    thickness = max(5, int(0.004 * w))
    if segments is not None:
        for x1, y1, x2, y2 in segments.reshape(-1, 4):
            cv2.line(line_mask, (x1, y1), (x2, y2), 255, thickness)

    no_lines = cv2.subtract(ink, line_mask)
    return np.where(no_lines > 0, 0, 255).astype(np.uint8), line_mask

def clean_ink(flat, binary):
    """
    Trim the margin, then delete blobs that are paper edges or specks.
    Returns (clean_gray, clean_binary, debug) - debug shows kept=black, removed=red.
    """
    H, W = binary.shape
    mx, my = int(W * MARGIN_X), int(H * MARGIN_Y)
    flat = flat[my:H - my, mx:W - mx]
    binary = binary[my:H - my, mx:W - mx]
    h, w = binary.shape

    ink = (binary == 0).astype(np.uint8)       # ink = 1, page = 0
    n, labels, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)

    min_area = int(0.00002 * w * h)
    max_width = 0.5 * w

    keep = np.zeros_like(ink)
    removed = np.zeros_like(ink)

    for i in range(1, n):                      # label 0 is the page background
        x, y, bw, bh, area = stats[i]

        at_left, at_top = x == 0, y == 0
        at_right, at_bottom = (x + bw) >= w, (y + bh) >= h

        # Edge junk is stuck in a corner, or runs a long way along one edge
        in_corner = (at_left or at_right) and (at_top or at_bottom)
        long_top_bottom = (at_top or at_bottom) and bw > EDGE_FRACTION * w
        long_sides = (at_left or at_right) and bh > EDGE_FRACTION * h
        is_edge_junk = in_corner or long_top_bottom or long_sides

        if is_edge_junk or area < min_area or bw > max_width:
            removed[labels == i] = 1
        else:
            keep[labels == i] = 1

    clean_binary = np.where(keep == 1, 0, 255).astype(np.uint8)

    debug = np.full((h, w, 3), 255, dtype=np.uint8)
    debug[keep == 1] = (0, 0, 0)
    debug[removed == 1] = (255, 0, 0)          # RGB, so this is red in matplotlib
    return flat, clean_binary, debug


def preprocess(path):
    """Run the whole pipeline on one photo. Returns a dict of intermediate images."""
    image = cv2.imread(path)
    if image is None:
        raise FileNotFoundError(f"Could not read image: {path}")

    corners = find_paper(image)
    paper = warp_paper(image, corners)
    flat, binary = flatten_ink(paper)
    binary, lines = remove_ruled_lines(binary)
    clean_gray, clean_binary, debug = clean_ink(flat, binary)

    return {
        "paper": paper,
        "clean_gray": clean_gray,
        "clean_binary": clean_binary,
        "debug": debug,
    }


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "samples/bill1.jpg"
    stem = os.path.splitext(os.path.basename(src))[0]
    os.makedirs("output", exist_ok=True)

    result = preprocess(src)
    cv2.imwrite(f"output/{stem}_paper.jpg", result["paper"])
    cv2.imwrite(f"output/{stem}_clean_gray.png", result["clean_gray"])
    cv2.imwrite(f"output/{stem}_clean_binary.png", result["clean_binary"])
    cv2.imwrite(f"output/{stem}_debug.png", cv2.cvtColor(result["debug"], cv2.COLOR_RGB2BGR))
    print(f"Saved results for {stem} in output/")