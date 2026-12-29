"""Rebuild Hari Zero Mono with Python 3.10+, fonttools 4.69.1 and Google woff2 tools.
Pass either or both of Hari Mono v1.1.0's unmodified upstream ZIP archives as arguments.
"""

import hashlib
import subprocess
import sys
from itertools import pairwise
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent

VERSION = "1.104"
ARCHIVES = {
    "6a3f6d289ff5fb7bf5cfca27d12c3ff6569c6a904bbdfd1cd74e93ae048dea61": "Desktop",
    "5d53b6aa599bca22c50dfc4be61a1a6bbf4120bf5be5c46c1e89bd2124e68438": "Web",
}


def steepen(f):
    """Re-cut the two counters along a steeper, centered diagonal.
    Keep the original outer contour, advance and perpendicular stroke weight.
    Intersect the cut with each inner wall, including its quadratic corners.
    """
    from math import atan, cos, hypot, sin, tan

    from fontTools.pens.basePen import decomposeQuadraticSegment
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    g = f["glyf"]["zero.VS01"]
    assert g.numberOfContours == 3 and not g.program.getBytecode()
    rec = RecordingPen()
    g.draw(rec, f["glyf"])
    contours = []
    for op, args in rec.value:
        if op == "moveTo":
            contours.append([])
        contours[-1].append((op, args))
    pen = TTGlyphPen(None)

    def segments(contour):
        p = start = contour[0][1][0]
        for op, args in contour[1:]:
            if op == "qCurveTo":
                for c, q in decomposeQuadraticSegment(args):
                    yield (p, c, q)
                    p = q
            else:
                q = start if op == "closePath" else args[0]
                if p != q:
                    yield (p, q)
                p = q

    # The upper and lower arcs between the original two diagonal cuts
    # together describe the complete inner bowl of the zero.
    arcs, cuts = [], []
    for contour in contours[1:]:
        parts = list(segments(contour))
        (i,) = [
            i
            for i, seg in enumerate(parts)
            if len(seg) == 2 and abs(seg[0][0] - seg[1][0]) > 180
        ]
        cuts.append(parts[i])
        arcs.append(parts[i + 1 :] + parts[:i])
    cx, cy = (sum(pt[k] for edge in cuts for pt in edge) / 4 for k in (0, 1))
    (x, y), (x1, y1) = cuts[0]
    half = abs((x1 - x) * (cy - y) - (y1 - y) * (cx - x)) / hypot(x1 - x, y1 - y)
    # Match the measured slash angles for upright and oblique separately.
    # Interpolate between Regular (400) and Bold (700) for the middle weights.
    weight = (f["OS/2"].usWeightClass - 400) / 300
    angles = (
        (atan(385 / 359), atan(637 / 588))
        if f["post"].italicAngle
        else (atan(385 / 248), atan(637 / 405))
    )
    a = angles[0] + weight * (angles[1] - angles[0])

    def height(pt):
        return cos(a) * (pt[1] - cy) - sin(a) * (pt[0] - cx)

    def mix(p, q, t):
        return tuple(u + t * (v - u) for u, v in zip(p, q))

    def split(s, t):
        if len(s) == 2:
            mid = mix(*s, t)
            return (s[0], mid), (mid, s[1])
        p, c, q = s
        l, r = mix(p, c, t), mix(c, q, t)
        mid = mix(l, r, t)
        return (p, l, mid), (mid, r, q)

    for idx, arc in enumerate(arcs):
        # Reconnect both side walls across the original slash before clipping.
        other = arcs[1 - idx]
        assert all(len(edge) == 2 for edge in (arc[0], arc[-1], other[0], other[-1]))
        arc = [(other[-1][0], arc[0][1]), *arc[1:-1], (arc[-1][0], other[0][1])]
        direction = 1 if max(p[1] for seg in arc for p in seg) > cy + 200 else -1

        def inside(p, direction=direction):
            return direction * height(p) >= half

        chain = []
        for seg in arc:
            left, right = inside(seg[0]), inside(seg[-1])
            if left == right:
                assert all(inside(p) == left for p in seg)
                if left:
                    chain.append(seg)
                continue
            low, high = 0.0, 1.0
            for _ in range(36):
                mid = (low + high) / 2
                if inside(split(seg, mid)[0][-1]) == left:
                    low = mid
                else:
                    high = mid
            chain.append(split(seg, mid)[0 if left else 1])
        assert all(first[-1] == second[0] for first, second in pairwise(chain))
        assert all(
            abs(direction * height(p) - half) < 1e-5
            for p in (chain[0][0], chain[-1][-1])
        )
        # Skip curve fragments shorter than one grid unit after rounding.
        from fontTools.misc.roundTools import otRound

        def snap(point):
            return tuple(otRound(x) for x in point)

        while snap(chain[0][0]) == snap(chain[0][-1]):
            chain.pop(0)
        # Snap the end on the straight wall using the rounded starting
        # point so rounding both joins independently cannot skew the angle.
        x0, y0 = snap(chain[0][0])
        x2, y2 = snap(chain[-1][-1])
        y_end = otRound(y0 + tan(a) * (x2 - x0))
        assert abs(y_end - y2) <= 2 and len(chain[-1]) == 2
        chain[-1] = (chain[-1][0], (x2, y_end))
        pen.moveTo(chain[0][0])
        for seg in chain:
            if len(seg) == 2:
                pen.lineTo(seg[-1])
            else:
                pen.qCurveTo(seg[1], seg[2])
        pen.closePath()
    result = pen.glyph(dropImpliedOnCurves=True)
    end = g.endPtsOfContours[0] + 1
    outer = type(g.coordinates)(g.coordinates[:end])
    outer.extend(result.coordinates)
    result.coordinates = outer
    result.flags = g.flags[:end] + result.flags
    result.endPtsOfContours = [end - 1] + [i + end for i in result.endPtsOfContours]
    result.numberOfContours += 1
    assert result.coordinates[:end] == g.coordinates[:end]
    f["glyf"]["zero.VS01"] = result
    f["head"].fontRevision = float(VERSION)
    for r in f["name"].names:
        if r.nameID in (3, 5):
            name = r.toUnicode()
            if r.nameID == 5:
                name = name.replace("Version 1.1.0", f"Version {VERSION}")
            else:
                name += f";HZM-{VERSION}"
            r.string = name.encode(r.getEncoding())


def remap(source, target):
    f = TTFont(source, recalcTimestamp=False)
    before = f.getBestCmap().copy()
    assert before[48] == "zero"
    with TTFont(source) as original:
        metrics = original["hmtx"]
        assert metrics["zero"] == metrics["zero.VS01"]
    for table in f["cmap"].tables:
        if table.cmap.get(48) == "zero":
            table.cmap[48] = "zero.VS01"
    for record in f["name"].names:
        if record.nameID in {1, 3, 4, 6, 16, 21, 25}:
            s = record.toUnicode()
            for old, new in [
                ("Hari Mono", "Hari Zero Mono"),
                ("Hari-Mono", "HariZeroMono"),
            ]:
                s = s.replace(old, new)
            record.string = s.encode(record.getEncoding())
    steepen(f)
    f.save(target)
    with TTFont(target, checkChecksums=2) as check, TTFont(source) as orig:
        assert check.getBestCmap() == {**before, 48: "zero.VS01"}
        assert check["name"].getBestFamilyName() == "Hari Zero Mono"
        assert check["hmtx"].metrics == orig["hmtx"].metrics
        assert check.getGlyphOrder() == orig.getGlyphOrder()
        for table in orig.reader.keys():  # noqa: SIM118 - SFNTReader has no __iter__
            if table not in (
                "head",
                "name",
                "cmap",
                "glyf",
                "loca",
                "maxp",
                "hhea",
                "hmtx",
            ):
                assert check.reader[table] == orig.reader[table], table
    print(target.name, len(before), "mapped characters, only U+0030 changed")


def build(archive, output):
    kind = ARCHIVES.get(hashlib.sha256(archive.read_bytes()).hexdigest())
    if kind is None:
        sys.exit(
            f"{archive}: expected unpatched HariMono.zip or HariMono-Web.zip v1.1.0"
        )
    dest = output / ("HariZeroMono-" + kind)
    dest.mkdir(exist_ok=True)
    with ZipFile(archive) as z, TemporaryDirectory() as tmp:
        work = Path(tmp)
        for info in z.infolist():
            if info.is_dir():
                continue
            path = Path(info.filename.split("/", 1)[1])
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(path)
            if kind == "Desktop" and path.parent == Path("Hinted"):
                # The contour edit requires an unhinted zero.
                continue
            data = z.read(info)
            if path.suffix == ".css":
                css = (
                    data.decode()
                    .replace("Hari Mono", "Hari Zero Mono")
                    .replace("HariMono-", "HariZeroMono-")
                )
                (dest / "hari-zero-mono.css").write_text(css)
            elif path.suffix in (".ttf", ".woff2"):
                original = work / path.name
                original.write_bytes(data)
                if kind == "Web":
                    subprocess.run(["woff2_decompress", original], check=True)
                out = work / ("HariZeroMono-" + path.stem.split("-", 1)[1] + ".ttf")
                remap(original.with_suffix(".ttf"), out)
                if kind == "Web":
                    subprocess.run(["woff2_compress", out], check=True)
                    expected = TTFont(out).getBestCmap()
                    subprocess.run(
                        ["woff2_decompress", out.with_suffix(".woff2")], check=True
                    )
                    with TTFont(out) as check:
                        assert check.getBestCmap() == expected
                        assert check["name"].getBestFamilyName() == "Hari Zero Mono"
                (dest / out.with_suffix(path.suffix).name).write_bytes(
                    out.with_suffix(path.suffix).read_bytes()
                )
            elif path == Path("LICENSE"):
                (dest / path).write_bytes(data)
            else:
                raise ValueError(path)

    assert (dest / "LICENSE").read_bytes() == (ROOT / "LICENSE").read_bytes()
    copyfile(ROOT / "templates" / (kind + ".txt"), dest / "README.txt")
    if kind == "Web":
        copyfile(ROOT / "templates" / "specimen.html", dest / "specimen.html")
    return dest


def package(folder):
    # Use fixed ZIP metadata for reproducible builds on a given toolchain.
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    target = out / (f"{folder.name}-{VERSION}.zip")
    with ZipFile(target, "w") as z:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                info = ZipInfo(path.relative_to(folder.parent).as_posix())
                info.external_attr = 0o100644 << 16
                z.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED)
    print(hashlib.sha256(target.read_bytes()).hexdigest(), target.name)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) < 2:
        sys.exit("Run python3 build_hari_zero.py ARCHIVE.zip [...] without -O")
    with TemporaryDirectory() as tmp:
        for arg in sys.argv[1:]:
            package(build(Path(arg), Path(tmp)))
