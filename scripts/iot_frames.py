"""Render the turntable frames for the IoT Visualized card.

    python scripts/iot_frames.py <path to iot-visualized checkout>

Uses that repo's own viewer (?thumb&clear&yaw=) and headless browser, so the
frames are exactly what the site shows. Writes assets/iot-frames/<id>_<k>.webp.
"""
import asyncio, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(IOT / "tools"))
import thumbs  # noqa: E402

BOARDS = ["esp32-devkitc", "arduino-uno-r3", "raspberry-pi-pico", "hc-sr04"]
YAWS = [-24 + 6 * k for k in range(9)]           # a 48 degree swing in 6 degree steps
OUT = ROOT / "assets" / "iot-frames"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    srv, base = thumbs.serve()
    try:
        jobs = [(f"{base}/components/{b}/?thumb&clear&yaw={y}", OUT / f"{b}_{k}.png", 640, 480,
                 "document.title==='ready'", False) for b in BOARDS for k, y in enumerate(YAWS)]
        asyncio.run(thumbs.capture(jobs, transparent=True))
    finally:
        srv.shutdown()
    from PIL import Image
    total = 0
    for p in sorted(OUT.glob("*.png")):
        im = Image.open(p).convert("RGBA").resize((400, 300), Image.LANCZOS)
        q = p.with_suffix(".webp")
        im.save(q, "WEBP", quality=62, method=6)
        total += q.stat().st_size
        p.unlink()
    print(f"{len(list(OUT.glob('*.webp')))} frames, {total // 1024} KB")


if __name__ == "__main__":
    main()
