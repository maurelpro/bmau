"""Generate PNG, ICO and ICNS variants of the final bmau logo.

Single source: ``assets/logo-bm.svg`` (validated final logo), rasterised
with CairoSVG when it is available, producing the ``logo-bm.*`` set. If
CairoSVG or libcairo is missing, the existing ``logo-bm.*`` files are kept
as-is and the build continues.

The historical Core Bus ``logo.*`` set was retired: its files are no longer
generated, embedded or packaged.
"""

from __future__ import annotations

import io
import struct
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

BM_SVG = ASSETS / "logo-bm.svg"
BM_PNG = ASSETS / "logo-bm.png"
BM_APP_PNG = ASSETS / "logo-bm-app.png"
BM_ICO = ASSETS / "logo-bm.ico"
BM_ICNS = ASSETS / "logo-bm.icns"
ICO_SIZES = [
    (16, 16),
    (24, 24),
    (32, 32),
    (48, 48),
    (64, 64),
    (128, 128),
    (256, 256),
]


def _render_bm_svg(size: int) -> Image.Image | None:
    """Rasterise ``assets/logo-bm.svg`` avec CairoSVG, si disponible."""
    if not BM_SVG.is_file():
        print("logo-bm.svg absent : logo-bm.* existants conserves")
        return None
    try:
        import cairosvg

        png = cairosvg.svg2png(
            url=str(BM_SVG),
            output_width=size,
            output_height=size,
        )
    except Exception as exc:  # CairoSVG/libcairo absent : garder l'existant
        print(f"logo-bm : rendu SVG ignore ({exc})")
        return None
    return Image.open(io.BytesIO(png)).convert("RGBA")


def _png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def _write_icns(path: Path, app_icon: Image.Image) -> None:
    # ICNS element types and the PNG sizes they carry.
    entries = (
        (b"icp4", 16),
        (b"icp5", 32),
        (b"icp6", 64),
        (b"ic07", 128),
        (b"ic08", 256),
        (b"ic09", 512),
        (b"ic10", 1024),
    )
    payload = bytearray()
    for kind, size in entries:
        png = _png_bytes(app_icon.resize((size, size), Image.Resampling.LANCZOS))
        payload += kind
        payload += struct.pack(">I", len(png) + 8)
        payload += png
    path.write_bytes(b"icns" + struct.pack(">I", len(payload) + 8) + payload)


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)

    bm_icon = _render_bm_svg(1024)
    if bm_icon is not None:
        bm_icon.save(BM_PNG, format="PNG", optimize=True)
        bm_icon.save(BM_APP_PNG, format="PNG", optimize=True)
        bm_icon.save(BM_ICO, format="ICO", sizes=ICO_SIZES)
        _write_icns(BM_ICNS, bm_icon)

    for path in (BM_PNG, BM_APP_PNG, BM_ICO, BM_ICNS):
        if path.is_file():
            print(f"{path.relative_to(ROOT)} {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
