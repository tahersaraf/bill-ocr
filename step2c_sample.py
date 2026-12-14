import cv2
import matplotlib.pyplot as plt

image = cv2.imread("samples/acidwala_bill.jpg")
small = cv2.resize(image, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)

plt.imshow(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
plt.title("Click 3 points on blank PAPER, then 3 on the BACKGROUND that leaked")
pts = plt.ginput(6, timeout=0)   # waits for 6 mouse clicks
plt.close()

def sample(x, y, r=5):
    # average a small 10x10 patch so one noisy pixel doesn't mislead us
    patch = hsv[int(y) - r:int(y) + r, int(x) - r:int(x) + r].reshape(-1, 3)
    return patch.mean(axis=0)   # returns H, S, V

for i, (x, y) in enumerate(pts):
    _, s, v = sample(x, y)
    label = "PAPER" if i < 3 else "BACKGROUND"
    print(f"{label:11s} at ({int(x)},{int(y)}): S={s:.0f}  V={v:.0f}")