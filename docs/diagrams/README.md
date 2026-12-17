# SAATHI diagrams

Circuit and architecture diagrams for the SAATHI firefighter wearable, built on
the MYOSA Mini kit. Each PNG is drawn by a matplotlib script in `src/`, so a
figure is changed by editing its script and rebuilding.

| Figure | Script | Shows |
| --- | --- | --- |
| `saathi_architecture.png` | `src/fig_architecture.py` | System block diagram: boot pod, wrist unit, command station |
| `saathi_bench_wiring.png` | `src/fig_bench_wiring.py` | Day-one bench setup: laptop, motherboard and the four boards on the JST chain |
| `saathi_wrist_addons.png` | `src/fig_wrist_addons.py` | Schematic of the motor driver, push button, battery sense divider and battery power chain |
| `saathi_boot_link_options.png` | `src/fig_boot_link_options.py` | Boot link option A (wired I2C) and option B (ESP-NOW) side by side |
| `saathi_pin_map.png` | `src/fig_pin_map.py` | Every ESP32 pin SAATHI uses, with its status |
| `saathi_oled_screens.png` | `tools/screens_sheet.py` | Every OLED screen, drawn by the firmware's own code on a laptop (`make -C firmware/host_tests screens`) |

## Rebuild

```
python3 docs/diagrams/src/make_all.py
```

Needs Python 3 with matplotlib and numpy. A single figure can be rebuilt by
running its own script, for example `python3 docs/diagrams/src/fig_pin_map.py`.

## Notes

- All figures are 1600 px wide and are meant to be embedded at 800 px.
- `src/saathi_style.py` holds the shared palette, fonts, block-diagram helpers
  and schematic symbols. Every figure uses a canvas 24 units wide, so sizes
  match across figures.
- On save, each script checks its figure for overlapping or clipped text and
  prints a warning for anything it finds. A clean build prints `ok` per figure.
- Header pins GPIO26, GPIO27, GPIO32, GPIO33, GPIO34 and the 5 V input are
  provisional until they are checked against the motherboard header silkscreen.
  Update `src/fig_pin_map.py` and the affected figures once they are confirmed.
