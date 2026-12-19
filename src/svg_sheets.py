"""Shared helpers: draw whole windows as SVG at logical 1x, render them at 4x, and cut the skin sheets out of them.

Cutting every sprite from the window it belongs to makes the joins between sprites match by construction.
"""
import io
import subprocess
import zipfile
from pathlib import Path

from PIL import Image

SCALE = 4
FONT_FILE = Path(__file__).resolve().parent / 'font/Inter-SemiBold.ttf'


class Pen:
    """Collects SVG elements; attribute names take _ for -."""

    def __init__(self):
        self.out = []

    def raw(self, s):
        self.out.append(s)

    @staticmethod
    def _attrs(k):
        return ' '.join(f'{n.replace("_", "-")}="{v}"' for n, v in k.items())

    def R(self, x, y, w, h, r=0, **k):
        self.raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" {self._attrs(k)}/>')

    def P(self, d, **k):
        self.raw(f'<path d="{d}" {self._attrs(k)}/>')

    def C(self, x, y, r, **k):
        self.raw(f'<circle cx="{x}" cy="{y}" r="{r}" {self._attrs(k)}/>')

    def T(self, s, x, y, size, fill, anchor='start', **k):
        s = s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        self.raw(f'<text x="{x}" y="{y}" font-family="Inter" font-weight="600" font-size="{size}" '
                 f'fill="{fill}" text-anchor="{anchor}" {self._attrs(k)}>{s}</text>')


def render(w, h, defs, pen):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
           f'<defs>{defs}</defs>{"".join(pen.out)}</svg>')
    png = subprocess.run(['resvg', '--skip-system-fonts', '--use-font-file', str(FONT_FILE), '--width', str(w * SCALE), '-', '-c'], input=svg.encode(),
                         capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert('RGBA')


def cut(img, x, y, w, h):
    s = SCALE
    assert 0 <= x and 0 <= y and (x + w) * s <= img.width and (y + h) * s <= img.height, (x, y, w, h, img.size)
    return img.crop((x * s, y * s, (x + w) * s, (y + h) * s))


class Sheet:
    def __init__(self, w, h, fill=(0, 0, 0, 255)):
        self.img = Image.new('RGBA', (w * SCALE, h * SCALE), fill)

    def put(self, x, y, piece):
        assert x * SCALE + piece.width <= self.img.width and y * SCALE + piece.height <= self.img.height, (x, y)
        self.img.paste(piece, (int(x * SCALE), int(y * SCALE)))


def pack(sheets, text_files, out):
    """Writes the .msz, with fixed dates so the same drawing gives the same bytes; MacAmp rejects the skin unless MAIN is 1100x464 and every side is a multiple of 4."""
    assert sheets['MAIN'].size == (275 * SCALE, 116 * SCALE)
    assert all(i.width % SCALE == 0 and i.height % SCALE == 0 for i in sheets.values())
    out = Path(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, img in sheets.items():
            b = io.BytesIO()
            img.save(b, 'PNG', optimize=True)
            z.writestr(zipfile.ZipInfo(f'{name}.png'), b.getvalue(), zipfile.ZIP_DEFLATED)
        for name, data in text_files.items():
            z.writestr(zipfile.ZipInfo(name), data, zipfile.ZIP_DEFLATED)
    return out
