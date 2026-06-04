import cv2
import numpy as np
import subprocess
import time
import os
from gpiozero import LED

red_led = LED(17)
green_led = LED(27)

RAM_DISK_PATH = "/dev/shm/stream.jpg"

lower_red = np.array([0, 120, 70])
upper_red = np.array([12, 255, 255])

lower_green = np.array([35, 70, 60])
upper_green = np.array([85, 255, 255])

MIN_AREA_THRESHOLD = 600

print("System processing started... Press Ctrl+C to terminate cleanly.")

try:
    while True:
        subprocess.run(
            [
                "rpicam-still",
                "-n",
                "-o",
                RAM_DISK_PATH,
                "--width",
                "320",
                "--height",
                "240",
                "--immediate",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        if os.path.exists(RAM_DISK_PATH):
            frame = cv2.imread(RAM_DISK_PATH)
            if frame is None:
                continue

            hsv_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            mask_red = cv2.inRange(hsv_frame, lower_red, upper_red)
            mask_green = cv2.inRange(hsv_frame, lower_green, upper_green)

            red_pixels = cv2.countNonZero(mask_red)
            green_pixels = cv2.countNonZero(mask_green)

            if red_pixels > MIN_AREA_THRESHOLD:
                red_led.on()
                green_led.off()
                print(f"--> RED DETECTED (Pixel Area: {red_pixels})")
            elif green_pixels > MIN_AREA_THRESHOLD:
                green_led.on()
                red_led.off()
                print(f"--> GREEN DETECTED (Pixel Area: {green_pixels})")
            else:
                red_led.off()
                green_led.off()
                print("Scanning...")

        time.sleep(0.1)

except KeyboardInterrupt:
    print("\nTerminating process safely...")

finally:
    red_led.off()
    green_led.off()
    if os.path.exists(RAM_DISK_PATH):
        os.remove(RAM_DISK_PATH)
    print("Cleanup complete.")
