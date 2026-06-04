# Embedded Color Detection Pipeline (Pi Zero 2 W)

A resource-optimized computer vision pipeline built for the Raspberry Pi Zero 2 W utilizing a legacy Camera Module v1.3. This system implements localized color segmentation to drive physical hardware indicators via GPIO, utilizing a custom volatile RAM-disk synchronization layer to bypass platform-specific kernel/driver bugs.

#### Video Demo: [Watch on YouTube](https://youtu.be/6AKMUl65xnQ?si=w7PE2gkOuZWgyUla)
---

## System Architecture & Hardware Constraints

Developing computer vision applications on constrained edge hardware (512MB shared RAM) requires specific mitigations to optimize throughput and preserve hardware longevity:

* **Subprocess V4L2 Hardware Abstracted Layer:** Standard OpenCV backend drivers (`V4L2` / `GStreamer`) conflict natively with the `libcamera` emulation stack on modern Debian Trixie/Bookworm cores when paired with legacy OmniVision OV5647 (v1.3) sensors. This results in kernel-level memory allocation failures (`Failed to allocate required memory`). This project bypasses the broken middleware layers entirely by executing native `rpicam-still` binaries via Python `subprocess` handles.
* **Volatile RAM-Disk I/O Synchronization:** To eliminate continuous disk-write amplification and protect the physical MicroSD card from flash memory cell degradation (wear-out), the system routes frame serialization through the Linux shared memory subsystem (`/dev/shm`). Frames are written, processed, and destroyed purely within volatile RAM.
* **Edge Performance Tuning:** Captures are downscaled at the hardware boundary to a low-latency matrix ($320 \times 240$ resolution at 15 FPS), minimizing CPU cache thrashing and maintaining a lightweight memory footprint.

---

## Hardware Configuration

The system uses two current-limiting LED indicator circuits mapped to the Broadcom (BCM) GPIO numbering scheme. Both circuits share a common reference ground.

### Pinout Mapping

| Component | BCM GPIO Pin | Physical Header Pin | Connection Logic |
| :--- | :--- | :--- | :--- |
| **Red LED Indicator** | GPIO 17 | Pin 11 | Anode (via 220Ω Resistor) |
| **Green LED Indicator** | GPIO 27 | Pin 13 | Anode (via 220Ω Resistor) |
| **Common Ground** | GND | Pin 9 | Cathode (Shared Rail) |

---

## Algorithmic Pipeline & Thresholds

The vision processing loop transforms the raw color space matrix to segment targets, filtering out digital grain, low-light sensor noise, and shadows.

```
              +-----------------------+
              |  rpicam-still Engine  |
              +-----------+-----------+
                          | (RAM I/O)
                          v
              +-----------------------+
              |  /dev/shm/stream.jpg  |
              +-----------+-----------+
                          | (cv2.imread)
                          v
              +-----------------------+
              |   BGR to HSV Matrix   |
              +-----------+-----------+
                          |
                 +--------+--------+
                 |                 |
                 v                 v
        +----------------+ +----------------+
        |    Red Mask    | |   Green Mask   |
        | (0-12 Hue Seg) | | (35-85 Hue Seg)|
        +--------+-------+ +--------+-------+
                 |                  |
                 +--------+---------+
                          | (cv2.countNonZero)
                          v
              +-----------------------+
              |  Morphological Area   |
              |     Verification      |
              +-----------+-----------+
                          | (> 600px Threshold)
                          v
              +-----------------------+
              | GPIO Trigger Signal  |
              +-----------------------+

```

### Color Space Boundary Parameters
To prevent ambient lighting variations and dark silhouettes from triggering false positives within the lower hue boundary limits, minimum saturation and value limits are tightly calibrated:

* **Red Filtering:**
    * *Lower Bound:* `[0, 120, 70]`
    * *Upper Bound:* `[12, 255, 255]`
    * *Design Note:* High saturation floor (`120`) prevents dark shadows and black surfaces from evaluating as false-positive low-spectrum red values.
* **Green Filtering:**
    * *Lower Bound:* `[35, 70, 60]`
    * *Upper Bound:* `[85, 255, 255]`
    * *Design Note:* The hue boundary is set to `35` to confidently isolate target variances like yellowish-green plastics without capturing ambient low-light environmental noise.
* **Minimum Target Contour Area (`MIN_AREA_THRESHOLD`):** `600` continuous matching pixels.

