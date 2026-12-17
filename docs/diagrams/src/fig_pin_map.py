"""Table of every ESP32 pin on the MYOSA motherboard that SAATHI uses.

Output: docs/diagrams/saathi_pin_map.png
"""
import saathi_style as s

DOC = "Documented by MYOSA"
PROV = "Provisional"

# (pin, function, where, status)
ROWS = [
    ("GPIO21", "I2C0 SDA: JST chain to BMP180, APDS9960 and OLED", "On-board", DOC),
    ("GPIO22", "I2C0 SCL: JST chain, 100 kHz", "On-board", DOC),
    ("GPIO2", "Blue LED: alarm indicator", "On-board", DOC),
    ("GPIO12", "Buzzer, active high: alarm sound", "On-board", DOC),
    ("GPIO0", "BOOT button: control button until a glove button is fitted", "On-board", DOC),
    ("GPIO26", "Vibration motor through 2N2222 driver", "Add-on (header)", PROV),
    ("GPIO27", "Push button to GND, internal pull-up", "Add-on (header)", PROV),
    ("GPIO34", "Battery sense through 100 kΩ + 100 kΩ divider", "Add-on (header)", PROV),
    ("GPIO32", "I2C1 SDA to boot pod MPU6050, link option A", "Add-on (header)", PROV),
    ("GPIO33", "I2C1 SCL to boot pod MPU6050, link option A", "Add-on (header)", PROV),
    ("3V3", "Supply for sensor boards and vibration motor", "On-board", DOC),
    ("5 V in", "Supply from MT3608, or USB-C plug if there is no 5 V pin", "Add-on (header)", PROV),
]

COLS = [("Pin", 0.9), ("Function", 3.4), ("Where", 14.3), ("Status", 18.7)]
ROW_H = 0.72


def main():
    table_top = 1.9 + ROW_H * (len(ROWS) + 1)
    h = table_top + 1.9
    fig, ax = s.canvas(h)
    s.title(ax, h, "ESP32 pin map",
            "Pins of the MYOSA motherboard used by the SAATHI wrist unit.")

    x0, x1 = 0.5, 23.5
    y = table_top - ROW_H
    for name, x in COLS:
        s.text(ax, x, y + ROW_H / 2, name, weight="bold", fs=s.FS_HEAD)
    s.wire(ax, [(x0, y), (x1, y)], color=s.INK, lw=s.LW)

    for i, (pin, func, where, status) in enumerate(ROWS):
        y -= ROW_H
        if i % 2 == 0:
            ax.add_patch(s.Rectangle((x0, y), x1 - x0, ROW_H, fc=s.PANEL, ec="none", zorder=1))
        cy = y + ROW_H / 2
        colour = s.BLUE if status == DOC else s.ORANGE
        s.text(ax, COLS[0][1], cy, pin, weight="bold", mono=True)
        s.text(ax, COLS[1][1], cy, func)
        s.text(ax, COLS[2][1], cy, where)
        ax.add_patch(s.Rectangle((COLS[3][1], cy - 0.11), 0.22, 0.22, fc=colour, ec=colour, zorder=3))
        s.text(ax, COLS[3][1] + 0.45, cy, status, color=colour)
    s.wire(ax, [(x0, y), (x1, y)], color=s.RULE, lw=s.LW)

    s.text(ax, x0 + 0.4, 1.3, "Provisional pins are to be confirmed against the header silkscreen "
           "when the kit arrives.", fs=s.FS_SMALL, color=s.MUTED)
    s.text(ax, x0 + 0.4, 0.85, "GPIO34 is an input-only pin, which is all the battery sense needs.",
           fs=s.FS_SMALL, color=s.MUTED)

    return s.save(fig, ax, "saathi_pin_map.png")


if __name__ == "__main__":
    main()
