# SAATHI diagrams

Circuit and architecture diagrams for the SAATHI firefighter wearable, built on
the MYOSA Mini kit. Each PNG is drawn by a Python script in `src/`, so a
figure is changed by editing its script and rebuilding.

| Figure | Script | Shows |
| --- | --- | --- |
| `saathi_architecture.png` | `src/fig_architecture.py` | System figure: photographs of the boot unit, wrist unit and command station with the links between them. Uses the photographs in `blog/` and `src/assets/` |
| `saathi_bench_wiring.png` | `src/fig_bench_wiring.py` | Bench setup for the first power-up: laptop, motherboard and the four boards on the JST chain |
| `saathi_wrist_addons.png` | `src/fig_wrist_addons.py` | Schematic of the motor driver, push button, battery sense divider and battery power chain (designed, not built) |
| `saathi_boot_link_options.png` | `src/fig_boot_link_options.py` | Boot link option A (wired I2C) and option B (ESP-NOW) side by side; option B was chosen |
| `saathi_pin_map.png` | `src/fig_pin_map.py` | The pin plan made before the kit arrived |
| `saathi_oled_screens.png` | `tools/screens_sheet.py` | Every OLED screen, drawn by the firmware's own code on a laptop (`make -C firmware/host_tests screens`) |

## Rebuild

```
python3 docs/diagrams/src/make_all.py
```

Needs Python 3 with matplotlib and numpy. A single figure can be rebuilt by
running its own script, for example `python3 docs/diagrams/src/fig_pin_map.py`.

## Notes

- The drawn figures are 1600 px wide and are meant to be embedded at 800 px.
  The architecture figure is 2240 px wide.
- `src/saathi_style.py` holds the shared palette, fonts, block-diagram helpers
  and schematic symbols. Every figure uses a canvas 24 units wide, so sizes
  match across figures.
- On save, each script checks its figure for overlapping or clipped text and
  prints a warning for anything it finds. A clean build prints `ok` per figure.
- GPIO26, GPIO27, GPIO32, GPIO33, GPIO34 and the 5 V input were planned for
  add-on circuits that were not built.
