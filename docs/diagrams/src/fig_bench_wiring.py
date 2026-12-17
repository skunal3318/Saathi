"""Day-one bench wiring: laptop, motherboard and all four boards on the JST chain.

Output: docs/diagrams/saathi_bench_wiring.png
"""
import saathi_style as s

H = 12.6

BOARDS = [
    ("MPU6050 board", "Accelerometer + gyroscope", "0x69", "foot motion (boot pod)"),
    ("BMP180 board", "Barometric pressure", "0x77", "floor changes"),
    ("APDS9960 board", "Gesture, proximity, light", "0x39", "glove gestures"),
    ("OLED board", "SSD1306, 128 x 64 pixels", "0x3C", "status display"),
]


def main():
    fig, ax = s.canvas(H)
    s.title(ax, H, "Day-one bench wiring",
            "First power-up of the MYOSA Mini kit: all four boards on one JST chain, powered from the laptop.")

    # ------------------------------------------------------------ top row
    top_y, top_h = 7.4, 3.0
    laptop = s.box(ax, 0.8, top_y, 5.0, top_h, "Laptop",
                   ["Powers the kit over USB-C", "Uploads the I2C scanner", "Shows the scan result"])
    mb = s.box(ax, 9.0, top_y, 7.4, top_h, "MYOSA motherboard",
               ["ESP32-WROOM-32E", "I2C port: SDA GPIO21, SCL GPIO22", "Bus speed 100 kHz",
                "On board: buzzer GPIO12, LED GPIO2"],
               fill=s.BLUE_FILL, edge=s.BLUE, lw=1.8)
    s.box(ax, 18.6, top_y, 4.6, top_h, "Expected I2C scan",
          ["0x39  APDS9960", "0x3C  OLED", "0x69  MPU6050", "0x77  BMP180"], mono=True, fill=s.PANEL,
          edge=s.RULE)

    s.wire(ax, [laptop.right(), mb.left()], color=s.INK, lw=s.LW_LINK)
    s.plug(ax, *laptop.right(), color=s.INK)
    s.plug(ax, *mb.left(), color=s.INK)
    xm = (laptop.right()[0] + mb.left()[0]) / 2
    s.text(ax, xm, mb.cy + 0.38, "USB-C cable", fs=s.FS_SMALL, ha="center")
    s.text(ax, xm, mb.cy - 0.38, "power and data", fs=s.FS_SMALL, ha="center", color=s.MUTED)

    # --------------------------------------------------------- board row
    row_y, row_h, bw, gap = 1.9, 3.0, 5.0, 0.8
    boxes = []
    for i, (name, chip, addr, use) in enumerate(BOARDS):
        boxes.append(s.box(ax, 0.8 + i * (bw + gap), row_y, bw, row_h, name,
                           [chip, ("I2C address " + addr, s.BLUE), "Used for:", use]))

    # JST chain: motherboard port to the first board, then board to board
    drop_x, run_y = 10.0, 6.05
    path = [(drop_x, top_y), (drop_x, run_y), (boxes[0].cx, run_y), boxes[0].top()]
    s.wire(ax, path, color=s.BLUE, lw=s.LW_LINK)
    s.plug(ax, *path[0])
    s.plug(ax, *path[-1])
    for a, b in zip(boxes, boxes[1:]):
        s.wire(ax, [a.right(), b.left()], color=s.BLUE, lw=s.LW_LINK)
        s.plug(ax, *a.right())
        s.plug(ax, *b.left())
    s.text(ax, boxes[0].cx + 0.3, run_y + 0.35, "4-wire JST cable: 3V3, GND, SDA, SCL",
           fs=s.FS_SMALL, color=s.BLUE)
    s.text(ax, drop_x + 0.5, run_y, "All boards share one I2C bus, so the chain order does not matter.",
           fs=s.FS_SMALL, color=s.MUTED)

    s.text(ax, 0.8, 1.0, "Pass: the scanner lists 0x39, 0x3C, 0x69 and 0x77. "
           "If an address is missing, reseat the JST cable on that board.", fs=s.FS_SMALL, color=s.MUTED)

    return s.save(fig, ax, "saathi_bench_wiring.png")


if __name__ == "__main__":
    main()
