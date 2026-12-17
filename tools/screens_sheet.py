"""Join the OLED screens drawn by firmware/host_tests into one picture.

    make -C firmware/host_tests screens
    python3 tools/screens_sheet.py firmware/host_tests/screens docs/diagrams/saathi_oled_screens.png

Each screen is 128 x 64 pixels, drawn by the firmware's own code. The sheet
shows them enlarged, white on black as on the display, with the file name
under each one. Give screen names after the output path to pick and order a
few of them, for example for the blog.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def read_pbm(path):
    words = path.read_text().split()
    if words[0] != "P1":
        raise ValueError(f"{path} is not a plain PBM file")
    width, height = int(words[1]), int(words[2])
    bits = "".join(words[3:])
    return np.array([int(b) for b in bits], dtype=np.uint8).reshape(height, width)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    folder, out, wanted = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    files = sorted(folder.glob("*.pbm"))
    if wanted:
        by_name = {f.stem.split("_", 1)[1]: f for f in files}
        files = [by_name[name] for name in wanted]
    if not files:
        sys.exit(f"no screens in {folder}")
    columns = min(4, len(files))
    rows = -(-len(files) // columns)
    fig, axes = plt.subplots(rows, columns, figsize=(3.4 * columns, 2.1 * rows), squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for ax, path in zip(axes.flat, files):
        ax.imshow(read_pbm(path), cmap="gray", vmin=0, vmax=1, interpolation="nearest")
        ax.set_title(path.stem.split("_", 1)[1].replace("_", " "), fontsize=9, y=-0.22)
    fig.tight_layout()
    fig.savefig(out, dpi=150, facecolor="white")
    print("wrote", out)


if __name__ == "__main__":
    main()
