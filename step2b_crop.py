import cv2
import numpy as np
import matplotlib.pyplot as plt

image = cv2.imread("samples/acidwala_bill.jpg")

# Work on a 4x smaller copy for detection (960 x 540)
scale = 0.25
small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

# HSV separates "color" (saturation) from "brightness" (value)
hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
h, s, v = cv2.split(hsv)

# Tunable thresholds: paper = low saturation AND bright
S_MAX = 32
V_MIN = 180
mask = ((s < S_MAX) & (v > V_MIN)).astype(np.uint8) * 255

# OPEN removes thin bridges and specks; CLOSE fills ink strokes inside the paper
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,
                        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE,
                        cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15)))

# Score each blob: big AND close to a rectangle wins
def score(contour):
    area = cv2.contourArea(contour)
    (_, _), (rw, rh), _ = cv2.minAreaRect(contour)
    rect_area = rw * rh
    if rect_area == 0:
        return 0
    return area * (area / rect_area)   # area x "rectangularity"

contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
best = max(contours, key=score)

# Bounding box in small-image coordinates, scaled back up to full-res
x, y, w, h_box = cv2.boundingRect(best)
pad = 15
x0 = max(int((x - pad) / scale), 0)
y0 = max(int((y - pad) / scale), 0)
x1 = int((x + w + pad) / scale)
y1 = int((y + h_box + pad) / scale)
crop = image[y0:y1, x0:x1]
cv2.imwrite("output/crop.jpg", crop)

# Debug view
overlay = small.copy()
cv2.drawContours(overlay, [best], -1, (0, 255, 0), 3)

fig, axes = plt.subplots(1, 4, figsize=(16, 6))
axes[0].imshow(s, cmap="gray");                              axes[0].set_title("Saturation")
axes[1].imshow(mask, cmap="gray");                           axes[1].set_title("Mask")
axes[2].imshow(cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB));    axes[2].set_title("Chosen blob")
axes[3].imshow(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB));       axes[3].set_title("Crop")
for a in axes:
    a.axis("off")
plt.show()