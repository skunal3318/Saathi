"""The two ways to link the boot pod to the wrist unit, side by side.

Output: docs/diagrams/saathi_boot_link_options.png
"""
import saathi_style as s

H = 13.4

WRIST_Y, WRIST_H = 8.6, 1.75   # motherboard box
POD_Y, POD_H = 2.6, 1.75       # boxes inside the boot pod
PANEL_Y, PANEL_H = 1.9, 9.6


def breakaway(ax, x, y, half=0.62):
    """Mated pair of connector halves across a vertical cable at (x, y)."""
    for dy in (0.0, -0.3):
        ax.add_patch(s.Rectangle((x - half, y + dy), 2 * half, 0.26, fc=s.WHITE, ec=s.INK,
                                 lw=s.LW, zorder=5))


def option_a(ax, x0):
    s.panel(ax, x0, PANEL_Y, 11.2, PANEL_H, "Option A: wired I2C (as proposed)")
    s.box(ax, x0 + 0.6, WRIST_Y, 10.0, WRIST_H, "Wrist unit: MYOSA motherboard",
          ["Second I2C controller at 100 kHz", "SDA1 on GPIO32, SCL1 on GPIO33"],
          fill=s.BLUE_FILL, edge=s.BLUE, lw=1.8)
    s.group(ax, x0 + 0.6, POD_Y - 0.3, 10.0, POD_H + 1.05, "Boot pod")
    s.box(ax, x0 + 0.9, POD_Y, 9.4, POD_H, "MPU6050 board",
          ["I2C address 0x69, worn on the instep", "Powered from the wrist unit over the cable"])

    # four cores between the two boards, with a breakaway connector near each end
    cx = x0 + 8.9
    top, bottom = WRIST_Y, POD_Y - 0.3 + POD_H + 1.05
    for dx in (-0.36, -0.12, 0.12, 0.36):
        s.wire(ax, [(cx + dx, top), (cx + dx, POD_Y + POD_H)], color=s.BLUE, lw=1.6, zorder=4)
    upper, lower = top - 0.6, bottom + 0.65
    breakaway(ax, cx, upper)
    breakaway(ax, cx, lower)

    tx = cx - 1.0
    mid = (upper + lower) / 2
    s.text(ax, tx, upper - 0.02, "Breakaway connector", fs=s.FS_SMALL, color=s.MUTED, ha="right")
    s.text(ax, tx, mid + 0.44, "About 1.8 m of 4-core shielded cable", color=s.BLUE, ha="right")
    s.text(ax, tx, mid, "Cores: 3V3, GND, SDA1, SCL1", color=s.BLUE, ha="right")
    s.text(ax, tx, mid - 0.44, "Runs from the wrist down to the boot", fs=s.FS_SMALL, color=s.MUTED,
           ha="right")
    s.text(ax, tx, lower - 0.02, "Breakaway connector", fs=s.FS_SMALL, color=s.MUTED, ha="right")

    s.text(ax, x0 + 0.1, 1.3, "Trade-off: one controller and one battery, but a cable down the leg.")


def option_b(ax, x0):
    s.panel(ax, x0, PANEL_Y, 11.2, PANEL_H, "Option B: ESP-NOW (current prototype)")
    s.box(ax, x0 + 0.6, WRIST_Y, 10.0, WRIST_H, "Wrist unit: MYOSA motherboard",
          ["Receives the frames on its own radio", "No extra header pins needed"],
          fill=s.BLUE_FILL, edge=s.BLUE, lw=1.8)
    s.group(ax, x0 + 0.6, POD_Y - 0.3, 10.0, POD_H + 1.05, "Boot pod")
    imu = s.box(ax, x0 + 0.9, POD_Y, 4.0, POD_H, "MPU6050 board",
                ["I2C address 0x69", "on the instep"])
    esp = s.box(ax, x0 + 6.3, POD_Y, 4.0, POD_H, "Boot ESP32",
                ["reads the MPU6050,", "sends ESP-NOW"])

    s.wire(ax, [imu.right(), esp.left()], color=s.BLUE, lw=s.LW_LINK)
    s.plug(ax, *imu.right())
    s.plug(ax, *esp.left())
    s.text(ax, (imu.right()[0] + esp.left()[0]) / 2, imu.cy + 0.36, "I2C", fs=s.FS_SMALL,
           ha="center", color=s.BLUE)

    ax_x = esp.cx
    s.arrow(ax, (ax_x, POD_Y + POD_H), (ax_x, WRIST_Y), color=s.ORANGE, dashed=True)
    mid = (POD_Y - 0.3 + POD_H + 1.05 + WRIST_Y) / 2
    s.text(ax, ax_x - 0.4, mid + 0.44, "ESP-NOW frames by radio", color=s.ORANGE, ha="right")
    s.text(ax, ax_x - 0.4, mid, "Channel 1", color=s.ORANGE, ha="right")
    s.text(ax, ax_x - 0.4, mid - 0.44, "No cable between boot and wrist", fs=s.FS_SMALL,
           color=s.MUTED, ha="right")

    s.text(ax, x0 + 0.1, 1.3, "Trade-off: no cable to snag, but a second ESP32 and battery.")


def main():
    fig, ax = s.canvas(H)
    s.title(ax, H, "Boot link options",
            "How the MPU6050 on the boot reaches the wrist unit. Option B is running now; "
            "option A is the proposed design.")
    option_a(ax, 0.5)
    option_b(ax, 12.3)
    x = s.legend_line(ax, 0.6, 0.55, "wired I2C", color=s.BLUE)
    s.legend_line(ax, x + 0.8, 0.55, "radio link (ESP-NOW)", color=s.ORANGE, dashed=True)
    return s.save(fig, ax, "saathi_boot_link_options.png")


if __name__ == "__main__":
    main()
