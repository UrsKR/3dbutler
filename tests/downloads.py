"""Files as the websites put them into a download, with invented names (RDM-01)."""

import io
import zipfile
from html import escape

from pypdf import PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    TextStringObject,
)

THING = "https://www.thingiverse.com/thing:1"
PAGE = "https://www.printables.com/model/77-pen-tray-with-a-lid"
BY_NC_SA = "http://creativecommons.org/licenses/by-nc-sa/4.0/"
CC0 = "https://creativecommons.org/share-your-work/public-domain/cc0/"
SITE = "https://makerworld.com"


def readme(title="Pen Tray", creator="Maker Max", link=THING, summary="A tray for pens. It has two parts.") -> bytes:
    text = f"{title} by {creator} on Thingiverse: {link}\n"
    return (text + (f"\nSummary:\n{summary}\n" if summary else "")).encode()


def license_text(creator="Maker Max", name="Creative Commons - Attribution") -> bytes:
    return f"This thing was created by Thingiverse user {creator}, and is licensed under {name}\n".encode()


def pdf(pages, title="Printables PDF") -> bytes:
    """pages: the lines of text and the links of each."""
    writer = PdfWriter()
    writer.add_metadata({"/Title": title})
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    for lines, links in pages:
        page = writer.add_blank_page(595, 842)
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
        content = DecodedStreamObject()
        shown = "".join("({}) Tj T*\n".format(line.replace("(", r"\(").replace(")", r"\)")) for line in lines)
        content.set_data(f"BT /F1 10 Tf 12 TL 40 800 Td\n{shown}ET".encode("latin-1"))
        page[NameObject("/Contents")] = writer._add_object(content)
        page[NameObject("/Annots")] = ArrayObject([DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Link"),
            NameObject("/Rect"): ArrayObject([FloatObject(n) for n in (0, 0, 9, 9)]),
            NameObject("/A"): DictionaryObject({NameObject("/S"): NameObject("/URI"), NameObject("/URI"): TextStringObject(link)}),
        }) for link in links])
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def printables(creator=("Maker Max",), title=("Pen Tray", "(with a Lid)"), page=PAGE, author="https://www.printables.com/@MakerMax_123",
               license_link=BY_NC_SA, first=(), text=("Print it flat.",), text_links=(),
               summary=("A tray for pens, which also", "holds rulers. It has a lid."), category="Household >  Office ") -> bytes:
    lines = [*first, "Summary", *summary, *([category] if category else []), "Tags: pen  tray", *text,
             *creator, *title, "VIEW IN BROWSER", "updated 1. 2. 2026 | published 1. 2. 2026"]
    links = [author, page, "https://www.printables.com/model?categoryId=3", *text_links]
    return pdf([(lines, links), (["License", "This work is licensed under a"], [license_link] * 6 if license_link else [])])


def makerworld(designer="Maker Max", license="Standard Digital File License", account="123456",
               description="<p>A <b>tray</b> for pens.</p><p>It has two parts.</p>", inside="", **more) -> bytes:
    """A 3MF file; without an account it is not from MakerWorld."""
    entries = {"Application": "Slicer 1.0", "Designer": designer, "License": license, "DesignerUserId": account,
               "Description": description, **more}
    metadata = "".join(f' <metadata name="{name}">{escape(value)}</metadata>\n' for name, value in entries.items())
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" '
             f'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n{metadata} <resources>{inside}</resources>\n <build/>\n</model>')
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("3D/3dmodel.model", model)
    return out.getvalue()
