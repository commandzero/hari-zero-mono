"""Audit release contents and compare both builds with the unpatched inventory."""

import hashlib
import io
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

from build_hari_zero import ROOT, VERSION

STYLES = (
    "Regular",
    "Italic",
    "Medium",
    "MediumItalic",
    "SemiBold",
    "SemiBoldItalic",
    "Bold",
    "BoldItalic",
)
# HariMono.zip v1.1.0 Unhinted, with only U+0030 remapped to zero.VS01.
INVENTORY = "0701dccf4fb1fb433d619711c0ee2ca999f33ed051ad1c2f700aa77c20b1f42e"


def outline(glyphs, name):
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    return pen.value


def check_face(desktop, web, style, tmp):
    stem = "HariZeroMono-" + style
    woff = tmp / (stem + ".woff2")
    woff.write_bytes(web.read("HariZeroMono-Web/" + woff.name))
    subprocess.run(["woff2_decompress", woff], check=True)
    ttf = desktop.read("HariZeroMono-Desktop/" + stem + ".ttf")
    with TTFont(io.BytesIO(ttf)) as d, TTFont(woff.with_suffix(".ttf")) as w:
        for font in (d, w):
            names = font["name"]
            assert names.getBestFamilyName() == "Hari Zero Mono"
            assert names.getDebugName(5) == f"Version {VERSION}"
            assert all(
                name in names.getDebugName(0)
                for name in ("Vimal Hari", "Ahmed Hatem", "Renzhi Li")
            )
            assert "SIL Open Font License, Version 1.1" in names.getDebugName(13)
            assert font["post"].isFixedPitch and len(font.getGlyphOrder()) == 11646
            cmap = font.getBestCmap()
            assert len(cmap) == 7758 and cmap[48] == "zero.VS01"
            data = "".join(f"{c:X} {g}\n" for c, g in sorted(cmap.items()))
            assert hashlib.sha256(data.encode()).hexdigest() == INVENTORY, style
            for table in font["cmap"].tables:
                assert table.cmap.items() <= cmap.items(), style
            assert all(font["hmtx"][cmap[c]][0] == 600 for c in range(32, 127))
        assert d["hmtx"].metrics == w["hmtx"].metrics
        dg, wg = d.getGlyphSet(), w.getGlyphSet()
        for c, name in cmap.items():
            assert outline(dg, name) == outline(wg, name), (style, hex(c))
        print(f"{style}: {len(cmap)} matching mappings and outlines")


def check_archive(z, kind, suffix):
    prefix = f"HariZeroMono-{kind}/"
    files = {f"HariZeroMono-{style}{suffix}" for style in STYLES}
    files.update({"LICENSE", "README.txt"})
    if kind == "Web":
        files.update({"specimen.html", "hari-zero-mono.css"})
    assert z.testzip() is None
    assert sorted(z.namelist()) == sorted(prefix + name for name in files)
    assert z.read(prefix + "LICENSE") == (ROOT / "LICENSE").read_bytes()
    assert (
        z.read(prefix + "README.txt")
        == (ROOT / "templates" / f"{kind}.txt").read_bytes()
    )


def verify():
    dist = ROOT / "dist"
    files = [f"HariZeroMono-{kind}-{VERSION}.zip" for kind in ("Desktop", "Web")]
    assert sorted(p.name for p in dist.glob("*.zip")) == files, (
        "Unexpected release ZIPs"
    )
    with (
        ZipFile(dist / files[0]) as desktop,
        ZipFile(dist / files[1]) as web,
        TemporaryDirectory() as folder,
    ):
        check_archive(desktop, "Desktop", ".ttf")
        check_archive(web, "Web", ".woff2")
        for style in STYLES:
            check_face(desktop, web, style, Path(folder))


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O to enable checks")
    verify()
