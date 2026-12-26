"""System block diagram: wrist unit, boot unit, command station.

Output: docs/diagrams/saathi_architecture.png
"""
import saathi_style as s

H = 13.2

# Row positions (bottom y, height) shared by all three columns.
TOP = (9.0, 1.85)
MID = (5.4, 2.1)
BOT = (1.9, 2.25)


def unit(ax, x, label, boards, head, lines, bus, extras):
    """One wearable unit: two sensor boards, a controller and two boxes below."""
    s.group(ax, x, 1.5, 7.0, 10.1, label)
    bx, bw = x + 0.25, 3.15
    cols = [bx, bx + bw + 0.2]
    tops = [s.box(ax, cols[i], TOP[0], bw, TOP[1], *boards[i]) for i in range(2)]
    main = s.box(ax, bx, MID[0], 6.5, MID[1], head, lines, fill=s.BLUE_FILL, edge=s.BLUE, lw=1.8)
    for i in range(2):
        b = s.box(ax, cols[i], BOT[0], bw, BOT[1], *extras[i])
        s.wire(ax, [(b.cx, MID[0]), b.top()], lw=s.LW)
    bus_y = 8.35
    s.wire(ax, [main.top(), (main.cx, bus_y)], color=s.BLUE, lw=s.LW_LINK)
    s.wire(ax, [(tops[0].cx, bus_y), (tops[1].cx, bus_y)], color=s.BLUE, lw=s.LW_LINK)
    for b in tops:
        s.wire(ax, [(b.cx, bus_y), b.bottom()], color=s.BLUE, lw=s.LW_LINK)
    s.text(ax, main.cx + 0.25, 7.9, bus, fs=s.FS_SMALL, color=s.BLUE)
    return main


def main():
    fig, ax = s.canvas(H)
    s.title(ax, H, "SAATHI system architecture",
            "A wrist unit and a boot unit, both built from the MYOSA Mini kit, and a command station.")

    wrist = unit(ax, 0.3, "Wrist unit",
                 [("APDS9960", ["proximity, 0x39", "glove gestures"]),
                  ("OLED", ["SSD1306, 0x3C", "arrow and status"])],
                 "MYOSA motherboard (ESP32)",
                 ["Man-down alarm and glove controls",
                  "Shows the arrow sent by the boot unit"],
                 "JST chain, I2C at 400 kHz",
                 [("On-board alerts", ["buzzer, GPIO12", "blue LED, GPIO2"]),
                  ("Power", ["5 V over USB", "from a power bank"])])

    boot = unit(ax, 9.0, "Boot unit",
                [("MPU6050", ["accel + gyro, 0x69", "sampled at 200 Hz"]),
                 ("BMP180", ["barometer, 0x77", "confirms floors"])],
                "ESP32 dev board",
                ["Tracks position, counts stairs and floors",
                 "Keeps the way back to the entrance"],
                "jumper wires, I2C at 400 kHz",
                [("Printed mount", ["sensor plate tied", "to the laces"]),
                 ("Power", ["5 V over USB", "from a power bank"])])

    s.group(ax, 17.7, 1.5, 6.0, 6.75, "Command station")
    gw = s.box(ax, 17.95, MID[0], 5.5, MID[1], "Gateway ESP32",
               ["hears both units by radio", "USB serial out, 460800 baud"])
    dash = s.box(ax, 17.95, BOT[0], 5.5, BOT[1], "Laptop",
                 ["Python dashboard: track, floor,", "alarms, link health;", "records every run"])
    s.arrow(ax, gw.bottom(), dash.top(), color=s.BLUE)
    s.text(ax, gw.cx + 0.25, (MID[0] + BOT[0] + BOT[1]) / 2, "USB", fs=s.FS_SMALL, color=s.BLUE)

    # Radio links. The boot unit talks to both; the wrist unit's alarm
    # events reach the gateway on the same channel.
    s.arrow(ax, boot.left(), wrist.right(), color=s.ORANGE, dashed=True)
    xm = (wrist.right()[0] + boot.left()[0]) / 2
    s.text(ax, xm, boot.cy + 0.35, "status, 10/s", fs=s.FS_SMALL, ha="center", color=s.ORANGE)
    s.text(ax, xm, boot.cy - 0.35, "return request", fs=s.FS_SMALL, ha="center", color=s.ORANGE)

    s.arrow(ax, boot.right(), gw.left(), color=s.ORANGE, dashed=True)
    xm = (boot.right()[0] + gw.left()[0]) / 2
    s.text(ax, xm, boot.cy + 0.35, "samples,", fs=s.FS_SMALL, ha="center", color=s.ORANGE)
    s.text(ax, xm, boot.cy - 0.35, "position", fs=s.FS_SMALL, ha="center", color=s.ORANGE)

    x = s.legend_line(ax, 0.5, 0.8, "wired data (I2C, USB)", color=s.BLUE)
    s.legend_line(ax, x + 0.8, 0.8, "radio link (ESP-NOW, channel 1)", color=s.ORANGE, dashed=True)

    return s.save(fig, ax, "saathi_architecture.png")


if __name__ == "__main__":
    main()
