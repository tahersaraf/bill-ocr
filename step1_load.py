import cv2
import matplotlib.pyplot as plt

image = cv2.imread("samples/acidwala_bill.jpg")

if image is None:
    raise FileNotFoundError("Image not found - check the path and filename")

print("Shape (height, width, channels):", image.shape)

# OpenCV loads images as BGR, matplotlib expects RGB
image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

plt.imshow(image_rgb)
plt.axis("off")
plt.title("Original bill photo")
plt.show()