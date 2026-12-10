"""Build the A.E.G.I.S. amber CRT icon without third-party packages.

The source art is drawn on 16x16 and 32x32 pixel grids, then scaled with
nearest-neighbour sampling so the icon stays crisp at Windows icon sizes.
"""
import struct
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

TRANSPARENT = (0, 0, 0, 0)
INK = (11, 14, 8, 255)
BORDER = (91, 58, 26, 255)
BODY = (58, 39, 20, 255)
BODY_HI = (139, 88, 42, 255)
BODY_LO = (37, 26, 14, 255)
SCREEN_EDGE = (107, 69, 31, 255)
SCREEN = (16, 20, 11, 255)
SCAN = (27, 31, 18, 255)
AMBER = (255, 158, 56, 255)
HOT = (255, 192, 106, 255)
DIM = (190, 126, 62, 255)
DARK_AMBER = (78, 52, 26, 255)


class Pixels:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.rows = [[TRANSPARENT for _ in range(width)] for _ in range(height)]

    def pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.rows[y][x] = color

    def rect(self, x0, y0, x1, y1, color):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.pixel(x, y, color)

    def hline(self, x0, x1, y, color):
        for x in range(x0, x1 + 1):
            self.pixel(x, y, color)

    def vline(self, x, y0, y1, color):
        for y in range(y0, y1 + 1):
            self.pixel(x, y, color)

    def rounded(self, x0, y0, x1, y1, radius, color):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                cx = min(max(x, x0 + radius), x1 - radius)
                cy = min(max(y, y0 + radius), y1 - radius)
                if (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
                    self.pixel(x, y, color)


def rounded_shell(canvas, monitor, screen):
    canvas.rounded(0, 0, canvas.width - 1, canvas.height - 1, 5 if canvas.width == 32 else 3, BORDER)
    canvas.rounded(1, 1, canvas.width - 2, canvas.height - 2, 4 if canvas.width == 32 else 2, INK)
    x0, y0, x1, y1 = monitor
    sx0, sy0, sx1, sy1 = screen
    canvas.rect(x0, y0, x1, y1, BODY)
    canvas.hline(x0 + 1, x1 - 1, y0, BODY_HI)
    canvas.vline(x0, y0 + 1, y1 - 1, BODY_HI)
    canvas.hline(x0 + 1, x1 - 1, y1, BODY_LO)
    canvas.vline(x1, y0 + 1, y1 - 1, BODY_LO)
    canvas.rect(sx0 - 1, sy0 - 1, sx1 + 1, sy1 + 1, SCREEN_EDGE)
    canvas.rect(sx0, sy0, sx1, sy1, SCREEN)


def draw_32():
    c = Pixels(32, 32)
    rounded_shell(c, (4, 5, 27, 24), (7, 8, 24, 20))
    for y in (11, 14, 17, 19):
        c.hline(7, 24, y, SCAN)

    # Terminal prompt and cursor.
    for x, y in ((9, 9), (10, 10), (11, 11), (10, 12), (9, 13)):
        c.pixel(x, y, HOT)
    c.hline(13, 16, 13, HOT)

    # Small share glyph made of three linked nodes.
    for x, y in ((19, 8), (20, 8), (19, 9), (20, 9)):
        c.pixel(x, y, AMBER)
    for x, y in ((22, 10), (23, 10), (22, 11), (23, 11)):
        c.pixel(x, y, AMBER)
    for x, y in ((19, 12), (20, 12), (19, 13), (20, 13)):
        c.pixel(x, y, AMBER)
    c.pixel(21, 9, DIM)
    c.pixel(21, 11, DIM)

    # Phosphor waveform near the bottom of the screen.
    wave = ((3, 19), (4, 18), (5, 18), (6, 20), (7, 21), (8, 19),
            (9, 17), (10, 16), (11, 17), (12, 19), (13, 20),
            (14, 18), (15, 16), (16, 17), (17, 18), (18, 17),
            (19, 18), (20, 20), (21, 21), (22, 19), (23, 18))
    for x, y in wave:
        c.pixel(x + 4, y, AMBER)

    # Bezel LED and monitor stand.
    c.hline(22, 23, 22, HOT)
    c.rect(14, 25, 17, 27, DARK_AMBER)
    c.vline(14, 25, 27, BODY_HI)
    c.rounded(10, 28, 21, 29, 1, BODY)
    c.hline(11, 20, 28, BODY_HI)

    # Tiny glass highlights keep the dark screen readable.
    c.hline(8, 12, 9, (49, 44, 25, 255))
    c.pixel(23, 8, (61, 51, 28, 255))
    return c


def draw_16():
    c = Pixels(16, 16)
    rounded_shell(c, (2, 2, 13, 12), (3, 3, 12, 10))
    c.hline(3, 12, 7, SCAN)
    c.hline(3, 12, 9, SCAN)

    for x, y in ((4, 5), (5, 6), (4, 7)):
        c.pixel(x, y, HOT)
    c.hline(6, 8, 7, HOT)
    c.pixel(10, 4, AMBER)
    c.pixel(11, 5, AMBER)
    c.pixel(10, 6, AMBER)
    c.pixel(10, 5, DIM)

    for x, y in ((4, 9), (5, 8), (6, 9), (7, 10), (8, 9), (9, 8), (10, 9), (11, 8)):
        c.pixel(x, y, AMBER)

    c.pixel(11, 10, HOT)
    c.rect(7, 13, 8, 13, DARK_AMBER)
    c.hline(5, 10, 14, BODY)
    c.hline(6, 9, 14, BODY_HI)
    return c


def scale_nearest(source, size):
    if size == source.width:
        return source
    result = Pixels(size, size)
    for y in range(size):
        sy = min(source.height - 1, int(y * source.height / size))
        for x in range(size):
            sx = min(source.width - 1, int(x * source.width / size))
            result.pixel(x, y, source.rows[sy][sx])
    return result


def png_bytes(canvas):
    raw = bytearray()
    for row in canvas.rows:
        raw.append(0)
        for red, green, blue, alpha in row:
            raw.extend((red, green, blue, alpha))

    def chunk(tag, payload):
        return (
            struct.pack(">I", len(payload))
            + tag
            + payload
            + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", canvas.width, canvas.height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def pack_ico(images):
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries = []
    payloads = []
    for size, data in images:
        dimension = 0 if size >= 256 else size
        entries.append(
            struct.pack("<BBBBHHII", dimension, dimension, 0, 0, 1, 32, len(data), offset)
        )
        payloads.append(data)
        offset += len(data)
    return header + b"".join(entries) + b"".join(payloads)


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    art16 = draw_16()
    art32 = draw_32()
    sources = {
        16: art16,
        24: scale_nearest(art16, 24),
        32: art32,
        48: scale_nearest(art32, 48),
        64: scale_nearest(art32, 64),
        128: scale_nearest(art32, 128),
        256: scale_nearest(art32, 256),
    }
    encoded = []
    for size in sorted(sources):
        data = png_bytes(sources[size])
        (ASSETS / ("icon_%d.png" % size)).write_bytes(data)
        encoded.append((size, data))
    (ASSETS / "app.ico").write_bytes(pack_ico(encoded))
    print("wrote", ASSETS / "app.ico")
    for size in sorted(sources):
        print("  %dpx %d bytes" % (size, (ASSETS / ("icon_%d.png" % size)).stat().st_size))


if __name__ == "__main__":
    main()
