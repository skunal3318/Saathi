"""System figure: photographs of the three parts of SAATHI with the links between them.

Output: docs/diagrams/saathi_architecture.png and a copy in blog/.
The photographs are the ones used in the blog, plus assets/command_station.jpg.
"""
import os
import shutil

import matplotlib
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FONTS = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")

W, H = 2240, 1170
INK = (25, 28, 32)
GREY = (90, 96, 104)
RADIO = (176, 78, 10)
USB = (28, 88, 160)
TOP, PHOTO_H = 120, 680


def font(size, bold=False):
    return ImageFont.truetype(os.path.join(FONTS, "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"), size)


def photo(canvas, draw, path, x, box=None, height=PHOTO_H, y=TOP):
    im = Image.open(path).convert("RGB")
    if box:
        im = im.crop(box)
    scale = height / im.height
    im = im.resize((round(im.width * scale), height), Image.LANCZOS)
    canvas.paste(im, (x, y))
    draw.rectangle((x - 1, y - 1, x + im.width, y + height), outline=INK, width=2)
    return im.width, scale


def tag(draw, point, at, text):
    """A label on a dark plate with a leader line to a part in a photograph."""
    f = font(30)
    w = draw.textlength(text, font=f)
    x, y = at
    px, py = point
    draw.line((px, py, x if x > px else x + w + 20, y + 22), fill=(255, 255, 255), width=3)
    draw.ellipse((px - 6, py - 6, px + 6, py + 6), fill=(255, 255, 255), outline=INK)
    draw.rectangle((x, y, x + w + 20, y + 48), fill=INK)
    draw.text((x + 10, y + 5), text, font=f, fill=(255, 255, 255))


def side_tag(draw, point, x, text):
    """A label beside a photograph, joined to the part by a thin line."""
    px, py = point
    draw.line((px, py, x - 8, py), fill=INK, width=2)
    draw.ellipse((px - 6, py - 6, px + 6, py + 6), fill=(255, 255, 255), outline=INK, width=2)
    draw.text((x, py - 20), text, font=font(30), fill=INK)


def dashed(draw, points, colour, width=5, dash=18, gap=12):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        t = 0.0
        while t < length:
            a, b = t / length, min(t + dash, length) / length
            draw.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b),
                      fill=colour, width=width)
            t += dash + gap


def head(draw, tip, direction, colour, size=20):
    x, y = tip
    dx, dy = direction
    draw.polygon([(x, y), (x - dx * size - dy * size * 0.6, y - dy * size - dx * size * 0.6),
                  (x - dx * size + dy * size * 0.6, y - dy * size + dx * size * 0.6)], fill=colour)


def centred(draw, x0, x1, y, text, colour, size=30):
    f = font(size)
    draw.text(((x0 + x1 - draw.textlength(text, font=f)) / 2, y), text, font=f, fill=colour)


def column(draw, x, title, lines):
    draw.text((x, TOP + PHOTO_H + 26), title, font=font(40, True), fill=INK)
    for i, line in enumerate(lines):
        draw.text((x, TOP + PHOTO_H + 92 + 46 * i), line, font=font(32), fill=INK)


def main():
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(canvas)
    blog = os.path.join(REPO, "blog")

    # Boot unit
    bx = 50
    bw, s = photo(canvas, d, os.path.join(blog, "saathi_boot_unit.jpg"), bx, (0, 150, 1200, 1756))
    tag(d, (bx + 390 * s, TOP + 290 * s), (bx + 16, TOP + 20), "MPU6050")
    tag(d, (bx + 800 * s, TOP + 410 * s), (bx + bw - 150, TOP + 20), "BMP180")
    tag(d, (bx + 640 * s, TOP + 690 * s), (bx + bw - 250, TOP + 330), "printed mount")
    tag(d, (bx + 330 * s, TOP + 1270 * s), (bx + bw - 210, TOP + 560), "ESP32 board")
    column(d, bx, "Boot unit", ["Samples the MPU6050 at 200 Hz", "Works out position, stairs and floor",
                                "Keeps the trail back to the entry"])

    # Wrist unit
    wx = bx + bw + 370
    ww, s = photo(canvas, d, os.path.join(blog, "saathi_wrist_worn.jpg"), wx)
    lx = wx + ww + 60
    side_tag(d, (wx + 430 * s, TOP + 330 * s), lx, "OLED display")
    side_tag(d, (wx + 420 * s, TOP + 760 * s), lx, "APDS9960")
    side_tag(d, (wx + 450 * s, TOP + 1180 * s), lx, "MYOSA motherboard")
    side_tag(d, (wx + 390 * s, TOP + 1510 * s), lx, "buzzer")
    column(d, wx, "Wrist unit", ["Man-down alarm and glove controls", "Shows distance, floor and return arrow",
                                 "Sounds the buzzer"])

    # Command station
    cx = W - 50 - 470
    cw, s = photo(canvas, d, os.path.join(HERE, "assets", "command_station.jpg"), cx, (0, 50, 780, 560), height=307)
    tag(d, (cx + 300 * s, TOP + 110 * s), (cx + 16, TOP + 150), "gateway ESP32")
    tag(d, (cx + 560 * s, TOP + 360 * s), (cx + cw - 130, TOP + 245), "laptop")
    dy = TOP + 307 + 60
    dash_h = PHOTO_H - 307 - 60
    photo(canvas, d, os.path.join(blog, "saathi_dashboard.png"), cx, height=round(470 * 988 / 1690), y=dy + (dash_h - 275) // 2)
    d.line((cx + cw // 2, TOP + 307 + 4, cx + cw // 2, dy + (dash_h - 275) // 2 - 4), fill=USB, width=5)
    head(d, (cx + cw // 2, dy + (dash_h - 275) // 2 - 2), (0, 1), USB)
    d.text((cx + cw // 2 + 18, TOP + 307 + 16), "USB", font=font(27), fill=USB)
    tag(d, (cx + 150, dy + (dash_h - 275) // 2 + 120), (cx + cw - 200, dy + (dash_h - 275) // 2 + 215), "dashboard")
    column(d, cx, "Command station", ["Gateway hears both units", "Draws path, floor and alarms",
                                      "Records every run"])

    # Radio links
    y = TOP + 300
    x0, x1 = bx + bw + 14, wx - 14
    dashed(d, [(x0, y), (x1, y)], RADIO)
    head(d, (x1, y), (1, 0), RADIO)
    centred(d, x0, x1, y - 52, "position, floor, arrow", RADIO)
    centred(d, x0, x1, y - 92, "ten times a second", RADIO)
    y2 = y + 110
    dashed(d, [(x1, y2), (x0, y2)], RADIO)
    head(d, (x0, y2), (-1, 0), RADIO)
    centred(d, x0, x1, y2 + 16, "return request", RADIO)

    y3 = TOP + 240
    dashed(d, [(wx + ww + 14, y3), (cx - 14, y3)], RADIO)
    head(d, (cx - 14, y3), (1, 0), RADIO)
    centred(d, wx + ww + 14, cx - 14, y3 - 50, "alarm and gesture notices", RADIO)

    top = 58
    dashed(d, [(bx + bw // 2, TOP - 6), (bx + bw // 2, top), (cx + cw // 2, top), (cx + cw // 2, TOP - 8)], RADIO)
    head(d, (cx + cw // 2, TOP - 4), (0, 1), RADIO)
    centred(d, bx + bw // 2, cx + cw // 2, top - 48, "sensor samples and the boot unit's own position", RADIO)

    # Legend
    ly = H - 52
    dashed(d, [(50, ly), (150, ly)], RADIO)
    d.text((170, ly - 18), "ESP-NOW radio, no router or network needed", font=font(27), fill=GREY)
    d.line((900, ly, 1000, ly), fill=USB, width=5)
    d.text((1020, ly - 18), "USB cable", font=font(27), fill=GREY)

    out = os.path.join(REPO, "docs", "diagrams", "saathi_architecture.png")
    canvas.save(out, optimize=True)
    shutil.copyfile(out, os.path.join(blog, "saathi_architecture.png"))
    print("wrote", out)


if __name__ == "__main__":
    main()
