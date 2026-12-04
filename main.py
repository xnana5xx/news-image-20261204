"""Copy the finished 4 December 2026 front page to the grader's output path.

The image lives in this repository at assets/entry.png. This program
verifies it is one whole PNG inside the competition's limits, then
writes the exact same bytes where the grader reads them. Standard
library only, no network, and every run writes identical bytes."""

import hashlib
import os
import pathlib
import struct
import zlib

BYTE_CAP = 1_048_576
SIDE_CAP = 1_024
PNG_SIG = b"\x89PNG\r\n\x1a\n"
IMAGE_PATH = pathlib.Path(__file__).resolve().parent / "assets" / "entry.png"


def fail(message):
    raise SystemExit("entry refused: " + message)


def out_file():
    folder = pathlib.Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "entry.png"


def validate_png(data):
    """Check data is one complete PNG within the limits; return (width, height)."""
    if len(data) < 8 or data[:8] != PNG_SIG:
        fail("committed image is not a PNG")
    if len(data) > BYTE_CAP:
        fail(f"committed image is {len(data)} bytes, over the 1 MiB cap")
    if data[12:16] != b"IHDR":
        fail("committed image has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if not 1 <= width <= SIDE_CAP or not 1 <= height <= SIDE_CAP:
        fail(f"committed image is {width}x{height}, outside the limits")
    pos, seen_end = 8, False
    while not seen_end:
        if pos + 8 > len(data):
            fail("committed image ends in the middle of a chunk header")
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        end = pos + 12 + length
        if end > len(data):
            fail(f"committed image cuts off inside its {kind!r} chunk")
        stored_crc = struct.unpack(">I", data[pos + 8 + length:end])[0]
        if zlib.crc32(kind + data[pos + 8:pos + 8 + length]) != stored_crc:
            fail(f"committed image has a bad CRC in its {kind!r} chunk")
        pos = end
        seen_end = kind == b"IEND"
    if pos != len(data):
        fail("committed image has trailing bytes after its IEND chunk")
    return width, height


def main():
    if not IMAGE_PATH.is_file():
        fail("committed image missing: " + str(IMAGE_PATH))
    data = IMAGE_PATH.read_bytes()
    width, height = validate_png(data)
    digest = hashlib.sha256(data).hexdigest()
    target = out_file()
    target.write_bytes(data)
    if target.stat().st_size != len(data):
        fail(f"wrote {target.stat().st_size} bytes, expected {len(data)}")
    written = target.read_bytes()
    if hashlib.sha256(written).hexdigest() != digest:
        fail("the written file differs from the committed image")
    # Re-validate the bytes on disk, so a truncated or altered write is
    # caught here instead of reaching the judge as a broken image.
    validate_png(written)
    print(f"entry.png: {width}x{height}, {len(data)} bytes, sha256={digest}")
    print(f"copied {IMAGE_PATH.name} to {target}")


if __name__ == "__main__":
    main()
