import cv2
import numpy as np
import matplotlib.pyplot as plt

paper = cv2.imread("output/paper.jpg")
gray = cv2.cvtColor(paper, cv2.COLOR_BGR2GRAY)
H, W = gray.shape
print("Paper size (W x H):", W, "x", H)

# Kernel must be wider than a pen stroke. Scale it with the image width
k = max(15, (W // 50) | 1)     # "| 1" forces an odd number
print("Kernel size:", k)

# 1) Estimate the background: dilate erases thin dark strokes, median smooths
bg = cv2.dilate(gray, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
bg = cv2.medianBlur(bg, k)

# 2) Divide: paper -> ~255 (white), ink -> darker
flat = cv2.divide(gray, bg, scale=255)

# 3) Otsu turns it into pure black ink on white
_, binary = cv2.threshold(flat, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

cv2.imwrite("output/flat.png", flat)
cv2.imwrite("output/binary.png", binary)

fig, axes = plt.subplots(1, 3, figsize=(16, 5))
axes[0].imshow(gray, cmap="gray");    axes[0].set_title("Gray (before)")
axes[1].imshow(flat, cmap="gray");    axes[1].set_title("Flattened")
axes[2].imshow(binary, cmap="gray");  axes[2].set_title("Binary ink")
for a in axes:
    a.axis("off")
plt.show()