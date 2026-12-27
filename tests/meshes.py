"""Real STL and 3MF files for preview tests (SPEC-009): cubes of a given edge length in mm."""

import base64
import struct
import zipfile
from pathlib import Path

# Corners and triangles (outward-facing) of a unit cube.
_CORNERS = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
_FACES = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
          (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]


def _vertices(size: float, offset=(0, 0, 0)) -> list[tuple[float, float, float]]:
    return [(x * size + offset[0], y * size + offset[1], z * size + offset[2]) for x, y, z in _CORNERS]


def binary_stl(path: Path, size: float = 20.0) -> Path:
    points = _vertices(size)
    data = bytearray(b"3D Butler test cube".ljust(80, b" ") + struct.pack("<I", len(_FACES)))
    for face in _FACES:
        data += struct.pack("<3f", 0, 0, 0)
        for index in face:
            data += struct.pack("<3f", *points[index])
        data += b"\0\0"
    path.write_bytes(bytes(data))
    return path


def ascii_stl(path: Path, size: float = 20.0) -> Path:
    points = _vertices(size)
    lines = ["solid cube"]
    for face in _FACES:
        lines += ["  facet normal 0 0 0", "    outer loop"]
        lines += [f"      vertex {x:g} {y:g} {z:g}" for x, y, z in (points[i] for i in face)]
        lines += ["    endloop", "  endfacet"]
    lines.append("endsolid cube")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
    "</Types>")
_RELS = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
    'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
    "</Relationships>")


def three_mf(path: Path, offsets=((0, 0, 0),), size: float = 20.0, unit: str | None = "millimeter") -> Path:
    """A 3MF with one object (and one build item) per offset; unit None leaves the attribute out."""
    objects, items = [], []
    for number, offset in enumerate(offsets, start=1):
        vertices = "".join(f'<vertex x="{x:g}" y="{y:g}" z="{z:g}"/>' for x, y, z in _vertices(size, offset))
        triangles = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in _FACES)
        objects.append(f'<object id="{number}" type="model"><mesh><vertices>{vertices}</vertices>'
                       f"<triangles>{triangles}</triangles></mesh></object>")
        items.append(f'<item objectid="{number}"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             f"<model {f'unit=\"{unit}\" ' if unit else ''}xml:lang=\"en-US\" "
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f"<resources>{''.join(objects)}</resources><build>{''.join(items)}</build></model>")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", _CONTENT_TYPES)
        archive.writestr("_rels/.rels", _RELS)
        archive.writestr("3D/3dmodel.model", model)
    return path


PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 32  # enough for the signature check of the cache


def png_image(width: int = 4, height: int = 4, rgb=(40, 120, 200)) -> bytes:
    """A real, small PNG (for pictures that a browser has to display)."""
    import zlib
    raw = b"".join(b"\0" + bytes(rgb) * width for _ in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def fcstd(path: Path, picture: bytes | None = None) -> Path:
    """A FreeCAD file as FreeCAD writes it: a zip archive, optionally with its preview picture (SPEC-012)."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("Document.xml", '<?xml version="1.0" encoding="utf-8"?><Document SchemaVersion="4"/>')
        if picture is not None:
            archive.writestr("thumbnails/Thumbnail.png", picture)
    return path


def obj(path: Path, size: float = 20.0, offset=(0, 0, 0), header: str = "") -> Path:
    """A Wavefront OBJ cube (SPEC-020); header lines (e.g. 'mtllib missing.mtl') come first."""
    lines = [header] if header else []
    lines += [f"v {x:g} {y:g} {z:g}" for x, y, z in _vertices(size, offset)]
    lines += [f"f {a + 1} {b + 1} {c + 1}" for a, b, c in _FACES]
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def f3d(path: Path, picture: bytes | None = None, folder: str = "FusionAssetName[Active]") -> Path:
    """A Fusion archive as found in the collection: a zip archive, optionally with its preview picture
    `<folder>/Previews/small.png` (SPEC-023 FUS-04)."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("Manifest.dat", "x")
        archive.writestr(f"{folder}/Manifest.dat", "x")
        if picture is not None:
            archive.writestr(f"{folder}/Previews/small.png", picture)
    return path


SMALL = png_image(96, 96)
LARGE = png_image(300, 300)


def thumbnail_block(data: bytes, width: int, height: int) -> str:
    encoded = base64.b64encode(data).decode()
    lines = [encoded[i:i + 76] for i in range(0, len(encoded), 76)]
    return (f"; THUMBNAIL_BLOCK_START\n;\n; thumbnail begin {width}x{height} {len(encoded)}\n"
            + "".join(f"; {line}\n" for line in lines) + "; thumbnail end\n; THUMBNAIL_BLOCK_END\n\n")


def gcode(pictures=((SMALL, 96, 96), (LARGE, 300, 300)), moves=2000, details=True) -> str:
    """A G-code file with the comments of Creality Print 7.3 (checked 2026-12-23); the values are invented."""
    head = ("; HEADER_BLOCK_START\n"
            "; generated by Example_Slicer V2.1.0 on 2026-12-23 at 09:00:00\n"
            "; total layer number: 11\n; HEADER_BLOCK_END\n\n")
    head += "".join(thumbnail_block(*p) for p in pictures)
    body = "".join(f"G1 X{i % 200}.0 Y{i % 150}.5 E0.0{i % 9}\n" for i in range(moves))
    tail = ""
    if details:
        tail = ("; filament used [mm] = 1677.63, 0.00, 0.00, 0.00\n"
                "; filament used [g] = 5.00, 0.00, 1.25, 0.00\n"
                "; total filament used [g] = 6.25\n"
                "; estimated printing time (normal mode) = 1h 9m 12s\n\n"
                "; CONFIG_BLOCK_START\n"
                "; filament_type = PLA;PETG;PETG;PLA\n"
                "; layer_height = 0.2\n"
                "; nozzle_diameter = 0.4,0.4\n"
                "; printer_model = Example Printer MK1\n"
                "; CONFIG_BLOCK_END\n")
    return head + body + tail
