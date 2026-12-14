import cv2
import numpy as np
import matplotlib.pyplot as plt

flat = cv2.imread("output/flat.png", 0)
binary = cv2.imread("output/binary.png", 0)
H, W = binary.shape

# 1) Trim the margin where paper edges / background show up
mx, my = int(W * 0.03), int(H * 0.04)
flat_c = flat[my:H - my, mx:W - mx]
bin_c = binary[my:H - my, mx:W - mx]
h, w = bin_c.shape

# 2) Ink = 1, page = 0 (connectedComponents wants the "thing" to be non-zero)
ink = (bin_c == 0).astype(np.uint8)

n, labels, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)

MIN_AREA = int(0.00002 * w * h)   # specks smaller than this are noise
MAX_WIDTH = 0.5 * w               # no handwriting blob is half the page wide

keep = np.zeros_like(ink)
removed = np.zeros_like(ink)

for i in range(1, n):             # label 0 is the background, so start at 1
    x, y, bw, bh, area = stats[i]

    at_left   = x == 0
    at_top    = y == 0
    at_right  = (x + bw) >= w
    at_bottom = (y + bh) >= h

    # Edge junk is stuck in a corner, or runs a long way along one edge
    in_corner          = (at_left or at_right) and (at_top or at_bottom)
    long_on_top_bottom = (at_top or at_bottom) and bw > 0.25 * w
    long_on_sides      = (at_left or at_right) and bh > 0.25 * h
    is_edge_junk = in_corner or long_on_top_bottom or long_on_sides

    if is_edge_junk or area < MIN_AREA or bw > MAX_WIDTH:
        removed[labels == i] = 1
    else:
        keep[labels == i] = 1

print(f"Blobs found: {n - 1}, kept: {len(np.unique(labels[keep == 1]))}")

# 3) Save: black ink on white page, plus the matching trimmed grayscale
clean = np.where(keep == 1, 0, 255).astype(np.uint8)
cv2.imwrite("output/clean_binary.png", clean)
cv2.imwrite("output/clean_gray.png", flat_c)

# Debug: red = removed, black = kept
debug = np.full((h, w, 3), 255, dtype=np.uint8)
debug[keep == 1] = (0, 0, 0)
debug[removed == 1] = (255, 0, 0)

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
axes[0].imshow(debug);                 axes[0].set_title("Kept (black) vs removed (red)")
axes[1].imshow(clean, cmap="gray");    axes[1].set_title("Clean binary")
for a in axes:
    a.axis("off")
plt.show()