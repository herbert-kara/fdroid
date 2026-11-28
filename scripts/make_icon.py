#!/usr/bin/env python3
"""Generate repo-icon.png (256x256 RGBA PNG) with no third-party deps.

Written to repo/icons/repo-icon.png - that is where `fdroid update` looks for the
file named by `repo_icon` in config.yml, and everything under repo/ is published.
Pure-python PNG writer (zlib + struct), so the icon is byte-identical every build.
"""
import os
import struct
import zlib

S = 256
RADIUS = 44
BG = (13, 17, 23, 255)          # #0d1117
FG = (126, 224, 184, 255)       # #7ee0b8
# the "F": vertical stem, top bar, middle bar
RECTS = [(66, 56, 112, 200), (66, 56, 194, 96), (66, 124, 162, 164)]


def in_round(x, y):
    r = RADIUS
    for cx, cy in ((r, r), (S - 1 - r, r), (r, S - 1 - r), (S - 1 - r, S - 1 - r)):
        if (x < r if cx == r else x > S - 1 - r) and (y < r if cy == r else y > S - 1 - r):
            return (x - cx) ** 2 + (y - cy) ** 2 <= r * r
    return True


def pixel(x, y):
    if not in_round(x, y):
        return (0, 0, 0, 0)
    for x0, y0, x1, y1 in RECTS:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return FG
    return BG


def png_bytes():
    raw = bytearray()
    for y in range(S):
        raw.append(0)  # filter type 0
        for x in range(S):
            raw.extend(pixel(x, y))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", S, S, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    icon_dir = os.path.join(root, "repo", "icons")
    os.makedirs(icon_dir, exist_ok=True)
    data = png_bytes()
    for path in (os.path.join(root, "repo-icon.png"),
                 os.path.join(root, "repo", "repo-icon.png"),
                 os.path.join(icon_dir, "repo-icon.png")):
        with open(path, "wb") as f:
            f.write(data)
        print(f"wrote {path} ({len(data)} bytes)")
