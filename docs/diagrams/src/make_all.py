"""Regenerate every SAATHI diagram.

Usage:  python3 docs/diagrams/src/make_all.py
The PNG files are written to docs/diagrams/.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fig_architecture
import fig_bench_wiring
import fig_boot_link_options
import fig_pin_map
import fig_wrist_addons

FIGURES = [fig_architecture, fig_bench_wiring, fig_wrist_addons, fig_boot_link_options, fig_pin_map]

if __name__ == "__main__":
    for module in FIGURES:
        module.main()
