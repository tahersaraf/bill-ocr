import cv2
import numpy as np
import matplotlib.pyplot as plt

image = cv2.imread("samples/acidwala_bill.jpg")
scale = 0.25
small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

# --- same detection as before, with the measured thresholds ---
hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
_, s, v = cv2.split(hsv)
S_MAX, V_MIN = 32, 180
mask = ((s < S_MAX) & (v > V_MIN)).astype(np.uint8) * 255
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,
                        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE,
                        cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15)))

def score(c):
    area = cv2.contourArea(c)
    (_, _), (rw, rh), _ = cv2.minAreaRect(c)
    return 0 if rw * rh == 0 else area * (area / (rw * rh))

contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
best = max(contours, key=score)

# --- new: hull -> rotated rectangle -> 4 corners ---
hull = cv2.convexHull(best)
rect = cv2.minAreaRect(hull)
box_small = cv2.boxPoints(rect)          # 4 corners, small-image coordinates
box_full = box_small / scale             # same corners on the full-res image

def order_corners(pts):
    """Return corners as top-left, top-right, bottom-right, bottom-left."""
    pts = np.array(pts, dtype="float32")
    sums = pts.sum(axis=1)               # x + y
    diffs = np.diff(pts, axis=1).ravel() # y - x
    return np.array([pts[np.argmin(sums)],    # top-left: smallest x+y
                     pts[np.argmin(diffs)],   # top-right: smallest y-x
                     pts[np.argmax(sums)],    # bottom-right: largest x+y
                     pts[np.argmax(diffs)]],  # bottom-left: largest y-x
                    dtype="float32")

src = order_corners(box_full)
tl, tr, br, bl = src

# Output size from the real side lengths
W = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
H = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))

dst = np.array([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]], dtype="float32")
M = cv2.getPerspectiveTransform(src, dst)
warped = cv2.warpPerspective(image, M, (W, H))
cv2.imwrite("output/paper.jpg", warped)
print("Warped size (W x H):", W, "x", H)

# --- debug view ---
overlay = small.copy()
cv2.drawContours(overlay, [hull], -1, (0, 255, 0), 2)                 # green = hull
cv2.polylines(overlay, [box_small.astype(int)], True, (0, 0, 255), 2) # red = rectangle

fig, axes = plt.subplots(1, 2, figsize=(12, 6))
axes[0].imshow(cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB)); axes[0].set_title("Hull (green) + rectangle (red)")
axes[1].imshow(cv2.cvtColor(warped, cv2.COLOR_BGR2RGB));  axes[1].set_title("Straightened")
for a in axes:
    a.axis("off")
plt.show()