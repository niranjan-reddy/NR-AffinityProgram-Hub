"""Generate a multi-resolution Windows icon without third-party dependencies."""
import math
import struct
import zlib
from pathlib import Path


def png(size):
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)

    # A swept-wing silhouette, in normalized coordinates, on a blue disc.
    plane = [(0.51, 0.12), (0.56, 0.17), (0.57, 0.41), (0.85, 0.61),
             (0.85, 0.70), (0.57, 0.61), (0.57, 0.78), (0.68, 0.86),
             (0.68, 0.91), (0.51, 0.86), (0.34, 0.91), (0.34, 0.86),
             (0.45, 0.78), (0.45, 0.61), (0.17, 0.70), (0.17, 0.61),
             (0.45, 0.41), (0.46, 0.17)]

    def inside(x, y):
        hit = False
        for i, (x1, y1) in enumerate(plane):
            x2, y2 = plane[i - 1]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                hit = not hit
        return hit

    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            px, py = (x + 0.5) / size, (y + 0.5) / size
            if math.hypot(px - 0.5, py - 0.5) > 0.48:
                color = (0, 0, 0, 0)
            elif inside(px, py):
                color = (255, 255, 255, 255)
            else:
                color = (15, int(135 - 60 * py), int(200 - 55 * py), 255)
            rows.extend(color)
    header = struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b'')


sizes = (16, 32, 48, 64, 128, 256)
images = [png(size) for size in sizes]
offset = 6 + 16 * len(images)
entries = bytearray()
for size, image in zip(sizes, images):
    entries.extend(struct.pack('<BBBBHHII', size % 256, size % 256, 0, 0, 1, 32, len(image), offset))
    offset += len(image)
Path(__file__).with_name('flightfolio.ico').write_bytes(struct.pack('<HHH', 0, 1, len(images)) + entries + b''.join(images))