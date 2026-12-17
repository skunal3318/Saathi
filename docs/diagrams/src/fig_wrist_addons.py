"""Schematic of the wrist unit add-on circuits and the battery power chain.

Output: docs/diagrams/saathi_wrist_addons.png
"""
import saathi_style as s

H = 17.8


def label(ax, x, y, ref, value, ha="left"):
    """Two-line component label: reference designator above its value."""
    s.text(ax, x, y + 0.22, ref, ha=ha, weight="bold")
    s.text(ax, x, y - 0.22, value, ha=ha)


def motor_driver(ax):
    s.panel(ax, 0.5, 7.7, 10.6, 8.2, "Vibration motor driver")
    base_y, node_x = 11.0, 5.7
    gnd_y = 9.3

    # GPIO26 -> R1 -> base node, R2 from the base node to ground
    s.tag(ax, 3.2, base_y, "GPIO26")
    s.resistor(ax, (3.2, base_y), (node_x, base_y))
    label(ax, 4.45, base_y + 0.72, "R1", "1 kΩ", ha="center")
    s.dot(ax, node_x, base_y)
    s.resistor(ax, (node_x, base_y), (node_x, gnd_y))
    s.ground(ax, node_x, gnd_y)
    label(ax, node_x - 0.4, (base_y + gnd_y) / 2, "R2", "10 kΩ", ha="right")

    # Q1, emitter to ground
    s.wire(ax, [(node_x, base_y), (node_x + 0.7, base_y)])
    col, emi = s.npn(ax, node_x + 0.7, base_y)
    s.wire(ax, [emi, (emi[0], gnd_y)])
    s.ground(ax, emi[0], gnd_y)
    label(ax, col[0] + 0.55, base_y, "Q1", "2N2222")

    # motor between 3V3 and the collector, D1 across the motor
    x = col[0]
    low, high = 12.4, 14.0
    s.wire(ax, [col, (x, low)])
    s.dot(ax, x, low)
    s.motor(ax, (x, high), (x, low))
    s.dot(ax, x, high)
    s.supply(ax, x, high, "3V3")
    label(ax, x - 0.7, (low + high) / 2, "M1", "vibration motor", ha="right")
    dx = x + 1.7
    s.wire(ax, [(x, low), (dx, low)])
    s.wire(ax, [(x, high), (dx, high)])
    s.diode(ax, (dx, low), (dx, high))
    label(ax, dx + 0.45, (low + high) / 2, "D1", "1N4148")
    s.text(ax, dx + 0.45, high - 0.05, "band to 3V3", fs=s.FS_SMALL, color=s.MUTED)

    s.text(ax, 0.85, 8.15, "GPIO26 high switches Q1 on. D1 absorbs the motor turn-off spike.",
           fs=s.FS_SMALL, color=s.MUTED)


def button(ax):
    s.panel(ax, 11.5, 7.7, 5.4, 8.2, "Push button")
    y = 12.0
    s.tag(ax, 13.3, y, "GPIO27")
    s.pushbutton(ax, (13.3, y), (15.6, y))
    s.wire(ax, [(15.6, y), (15.6, y - 0.8)])
    s.ground(ax, 15.6, y - 0.8)
    label(ax, 14.45, y + 1.05, "SW2", "push button", ha="center")
    s.text(ax, 11.85, 8.57, "Internal pull-up on GPIO27.", fs=s.FS_SMALL, color=s.MUTED)
    s.text(ax, 11.85, 8.15, "Reads low when pressed.", fs=s.FS_SMALL, color=s.MUTED)


def battery_sense(ax):
    s.panel(ax, 17.3, 7.7, 6.2, 8.2, "Battery sense")
    x, top, mid, bot = 20.2, 14.0, 12.2, 10.4
    s.tag(ax, x - 0.5, top, "VBAT", color=s.ORANGE)
    s.wire(ax, [(x - 0.5, top), (x, top)])
    s.resistor(ax, (x, top), (x, mid))
    s.dot(ax, x, mid)
    s.resistor(ax, (x, mid), (x, bot))
    s.ground(ax, x, bot)
    s.wire(ax, [(x, mid), (x + 0.9, mid)])
    s.tag(ax, x + 0.9, mid, "GPIO34", side="right")
    label(ax, x - 0.4, (top + mid) / 2 - 0.15, "R3", "100 kΩ", ha="right")
    label(ax, x - 0.4, (mid + bot) / 2, "R4", "100 kΩ", ha="right")
    s.text(ax, 17.65, 8.57, "GPIO34 reads half the cell voltage:", fs=s.FS_SMALL, color=s.MUTED)
    s.text(ax, 17.65, 8.15, "4.2 V at VBAT gives 2.1 V at the pin.", fs=s.FS_SMALL, color=s.MUTED)


def power_chain(ax):
    s.panel(ax, 0.5, 0.5, 23.0, 6.8, "Battery power chain")
    hi, lo = 4.9, 3.3

    # cell
    bx = 2.7
    s.battery(ax, (bx, hi), (bx, lo))
    s.text(ax, bx - 0.6, 4.52, "BT1", ha="right", weight="bold")
    s.text(ax, bx - 0.6, 4.1, "Li-ion cell", ha="right")
    s.text(ax, bx - 0.6, 3.68, "2000 mAh", ha="right")

    # charger
    u1 = s.ic_block(ax, 4.6, lo - 0.6, 3.4, hi - lo + 1.2,
                    left={"B+": hi, "B−": lo}, right={"OUT+": hi, "OUT−": lo})
    s.wire(ax, [(bx, hi), u1["B+"]])
    s.wire(ax, [(bx, lo), u1["B−"]])
    s.text(ax, 6.3, lo - 0.95, "U1", ha="center", weight="bold")
    s.text(ax, 6.3, lo - 1.37, "TP4056 charger", ha="center")
    s.text(ax, 6.3, lo - 1.79, "with protection", ha="center")

    # switch and the VBAT node
    sw_end, node_x = 10.9, 11.5
    s.switch(ax, u1["OUT+"], (sw_end, hi))
    label(ax, (u1["OUT+"][0] + sw_end) / 2, hi + 0.95, "SW1", "slide switch", ha="center")
    s.dot(ax, node_x, hi)
    s.wire(ax, [(node_x, hi), (node_x, hi + 0.9), (node_x + 0.3, hi + 0.9)])
    s.tag(ax, node_x + 0.3, hi + 0.9, "VBAT", side="right", color=s.ORANGE)

    # boost converter
    u2 = s.ic_block(ax, 13.8, lo - 0.6, 3.6, hi - lo + 1.2,
                    left={"VIN+": hi, "VIN−": lo}, right={"VOUT+": hi, "VOUT−": lo})
    s.wire(ax, [(sw_end, hi), u2["VIN+"]])
    s.wire(ax, [u1["OUT−"], u2["VIN−"]])
    s.dot(ax, node_x, lo)
    s.ground(ax, node_x, lo)
    s.text(ax, 15.6, lo - 0.95, "U2", ha="center", weight="bold")
    s.text(ax, 15.6, lo - 1.37, "MT3608 boost converter", ha="center")
    s.text(ax, 15.6, lo - 1.79, "set to 5.0 V", ha="center")

    # motherboard supply input
    mb = s.ic_block(ax, 19.9, lo - 0.6, 3.1, hi - lo + 1.2, left={"5 V in": hi, "GND": lo})
    s.wire(ax, [u2["VOUT+"], mb["5 V in"]])
    s.wire(ax, [u2["VOUT−"], mb["GND"]])
    s.text(ax, (u2["VOUT+"][0] + mb["5 V in"][0]) / 2, hi + 0.3, "5.0 V", ha="center", fs=s.FS_SMALL)
    s.text(ax, 21.45, lo - 0.95, "MYOSA", ha="center", weight="bold")
    s.text(ax, 21.45, lo - 1.37, "motherboard", ha="center")

    s.text(ax, 0.85, 0.95, "Set the MT3608 output to 5.0 V before connecting it. "
           "If the motherboard has no 5 V pin, feed it through a USB-C plug.",
           fs=s.FS_SMALL, color=s.MUTED)


def main():
    fig, ax = s.canvas(H)
    s.title(ax, H, "Wrist unit add-on circuits",
            "GPIO26, GPIO27 and GPIO34 are provisional: confirm them against the header silkscreen "
            "when the kit arrives.")
    motor_driver(ax)
    button(ax)
    battery_sense(ax)
    power_chain(ax)
    s.text(ax, 23.5, H - 0.6, "Nets with the same name are connected.", fs=s.FS_SMALL,
           color=s.MUTED, ha="right")
    return s.save(fig, ax, "saathi_wrist_addons.png")


if __name__ == "__main__":
    main()
