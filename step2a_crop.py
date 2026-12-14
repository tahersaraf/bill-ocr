import cv2
import numpy as np
import matplotlib.pyplot as plt

image = cv2.imread("samples/acidwala_bill.jpg")
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

# Blur to remove small texture noise before thresholding
blur = cv2.GaussianBlur(gray, (7, 7), 0)

# Otsu picks the threshold automatically (bright paper vs dark background)
_, mask = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

# Close small holes (ink strokes inside the paper) so the paper is one solid blob
kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25))
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

# Find blobs and keep the biggest one
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
largest = max(contours, key=cv2.contourArea)

# Bounding box around the paper, with a small margin
x, y, w, h = cv2.boundingRect(largest)
pad = 10
x0, y0 = max(x - pad, 0), max(y - pad, 0)
crop = image[y0:y + h + pad, x0:x + w + pad]

cv2.imwrite("output/crop.jpg", crop)

fig, axes = plt.subplots(1, 3, figsize=(12, 5))
axes[0].imshow(cv2.cvtColor(image, cv2.COLOR_BGR2RGB)); axes[0].set_title("Original")
axes[1].imshow(mask, cmap="gray");                       axes[1].set_title("Mask")
axes[2].imshow(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB));   axes[2].set_title("Crop")
for a in axes: a.axis("off")
plt.show()