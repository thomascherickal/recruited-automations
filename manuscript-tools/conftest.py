"""Shared helpers for the manuscript-tools tests: tiny .docx files built in memory."""
import zipfile

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def make_docx(path, body="", header=None, settings="<w:settings><w:displayBackgroundShape/></w:settings>",
              background=False, pgsz=True, bad=False):
    sect = '<w:sectPr><w:pgSz w:w="8640" w:h="12960"/></w:sectPr>' if pgsz else ""
    bg = '<w:background w:color="FBF8F1"/>' if background else ""
    doc = f'<w:document {NS}>{bg}<w:body>{body}{sect}</w:body></w:document>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        if not bad:
            z.writestr("word/document.xml", doc)
        z.writestr("word/settings.xml", settings)
        if header is not None:
            z.writestr("word/header1.xml", header)
        z.writestr("docProps/core.xml", "<cp/>")
    return path


def read(path, name):
    with zipfile.ZipFile(path) as z:
        return z.read(name).decode()


BODY = '<w:p><w:r><w:rPr><w:color w:val="6E5000"/></w:rPr><w:t>link</w:t></w:r></w:p>'
HDR = f"<w:hdr {NS}><w:p><w:r><w:t>RECRUITED</w:t></w:r></w:p></w:hdr>"
