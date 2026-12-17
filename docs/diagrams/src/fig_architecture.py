"""System block diagram: boot pod, wrist unit, command station.

Output: docs/diagrams/saathi_architecture.png
"""
import saathi_style as s

H = 13.2

# Row positions (bottom y, height) shared by all three columns.
TOP = (9.0, 1.85)
MID = (5.4, 2.1)
BOT = (1.9, 2.25)


def main():
    fig, ax = s.canvas(H)
    s.title(ax, H, "SAATHI system architecture",
            "A boot-mounted motion sensor, a wrist unit built on the MYOSA Mini kit, and a command station.")

    # ---------------------------------------------------------- boot pod
    s.group(ax, 0.3, 1.5, 4.9, 6.75, "Boot pod")
    imu = s.box(ax, 0.55, MID[0], 4.4, MID[1], "MPU6050 board",
                ["accelerometer + gyro", "I2C address 0x69", "worn on the instep"])
    s.box(ax, 0.55, BOT[0], 4.4, BOT[1], "Link to wrist",
          ["A: 1.8 m cable, I2C", "B: boot ESP32,", "    ESP-NOW"])

    # -------------------------------------------------------- wrist unit
    s.group(ax, 6.8, 1.5, 10.8, 10.1, "Wrist unit (MYOSA Mini kit)")
    bx, bw, gap = 7.05, 3.3, 0.2
    cols = [bx + i * (bw + gap) for i in range(3)]
    sensors = [
        s.box(ax, cols[0], TOP[0], bw, TOP[1], "BMP180", ["barometer, 0x77", "floor changes"]),
        s.box(ax, cols[1], TOP[0], bw, TOP[1], "APDS9960", ["gesture, 0x39", "glove gestures"]),
        s.box(ax, cols[2], TOP[0], bw, TOP[1], "OLED", ["SSD1306, 0x3C", "status display"]),
    ]
    mb = s.box(ax, bx, MID[0], 10.3, MID[1], "MYOSA motherboard (ESP32-WROOM-32E)",
               ["Tracks position from boot motion and counts floors",
                "Raises alarms, drives the display, reports by radio"],
               fill=s.BLUE_FILL, edge=s.BLUE, lw=1.8)
    alerts = s.box(ax, cols[0], BOT[0], bw, BOT[1], "On-board alerts",
                   ["buzzer, GPIO12", "blue LED, GPIO2"])
    addons = s.box(ax, cols[1], BOT[0], bw, BOT[1], "Header add-ons",
                   ["motor, GPIO26", "button, GPIO27", "battery, GPIO34"])
    power = s.box(ax, cols[2], BOT[0], bw, BOT[1], "Battery power",
                  ["Li-ion 2000 mAh", "TP4056 charger", "MT3608, 5.0 V"])

    # I2C bus from the motherboard up to the three sensor boards
    bus_y = 8.35
    s.wire(ax, [mb.top(), (mb.cx, bus_y)], color=s.BLUE, lw=s.LW_LINK)
    s.wire(ax, [(sensors[0].cx, bus_y), (sensors[2].cx, bus_y)], color=s.BLUE, lw=s.LW_LINK)
    for b in sensors:
        s.wire(ax, [(b.cx, bus_y), b.bottom()], color=s.BLUE, lw=s.LW_LINK)
    s.text(ax, mb.cx + 0.25, 7.9, "JST chain, I2C at 100 kHz", fs=s.FS_SMALL, color=s.BLUE)

    # motherboard to alerts, add-ons and power
    s.arrow(ax, (alerts.cx, MID[0]), alerts.top(), lw=s.LW)
    s.arrow(ax, (addons.cx, MID[0]), addons.top(), lw=s.LW, heads="<->")
    s.arrow(ax, power.top(), (power.cx, MID[0]), lw=s.LW)
    s.text(ax, power.cx + 0.2, (MID[0] + BOT[0] + BOT[1]) / 2, "5 V", fs=s.FS_SMALL, color=s.MUTED)

    # --------------------------------------------------- command station
    s.group(ax, 19.2, 1.5, 4.5, 6.75, "Command station")
    gw = s.box(ax, 19.45, MID[0], 4.0, MID[1], "Gateway ESP32",
               ["ESP-NOW in", "USB serial out", "460800 baud"])
    dash = s.box(ax, 19.45, BOT[0], 4.0, BOT[1], "Laptop",
                 ["Python dashboard", "position, floor", "and alarms"])
    s.arrow(ax, gw.bottom(), dash.top(), color=s.BLUE)
    s.text(ax, gw.cx + 0.25, (MID[0] + BOT[0] + BOT[1]) / 2, "USB", fs=s.FS_SMALL, color=s.BLUE)

    # ------------------------------------------------ links between units
    s.arrow(ax, imu.right(), mb.left())
    xm = (imu.right()[0] + mb.left()[0]) / 2
    s.text(ax, xm, mb.cy + 0.35, "IMU data", fs=s.FS_SMALL, ha="center")
    s.text(ax, xm, mb.cy - 0.35, "link A or B", fs=s.FS_SMALL, ha="center", color=s.MUTED)

    s.arrow(ax, mb.right(), gw.left(), color=s.ORANGE, dashed=True)
    xm = (mb.right()[0] + gw.left()[0]) / 2
    s.text(ax, xm, mb.cy + 0.35, "ESP-NOW", fs=s.FS_SMALL, ha="center", color=s.ORANGE)
    s.text(ax, xm, mb.cy - 0.35, "channel 1", fs=s.FS_SMALL, ha="center", color=s.ORANGE)

    # -------------------------------------------------------------- legend
    x = s.legend_line(ax, 0.5, 0.8, "wired data (I2C, USB)", color=s.BLUE)
    x = s.legend_line(ax, x + 0.8, 0.8, "radio link (ESP-NOW)", color=s.ORANGE, dashed=True)
    s.legend_line(ax, x + 0.8, 0.8, "boot link, option A or B", color=s.INK)

    return s.save(fig, ax, "saathi_architecture.png")


if __name__ == "__main__":
    main()
