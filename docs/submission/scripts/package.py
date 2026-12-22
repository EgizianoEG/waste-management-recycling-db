from pathlib import Path
from pypdf import PdfWriter, PdfReader

SCRIPTS_DIR = Path(__file__).resolve().parent
TMP_DIR = SCRIPTS_DIR.parent / '.tex-tmp'
PDF_DIR = SCRIPTS_DIR.parent / 'pdf'
ERD_PDF_DIR = SCRIPTS_DIR.parents[1] / 'erd' / 'pdf'

def resolve_part(name):
    built = TMP_DIR / name
    return built if built.exists() else PDF_DIR / name

for output,items,mm,expected_pages in [
    ('submission-A4',[
        (str(resolve_part('report.pdf')),'Project report'),
        (str(resolve_part('dictionary.pdf')),'Appendix A. Data dictionary'),
        (str(resolve_part('queries.pdf')),'Appendix B. Queries, algebra and results'),
        (str(resolve_part('repo-qr.pdf')),'Repository QR Code'),
    ],(210,297),31)]:
    writer=PdfWriter()
    for file,title in items:
        writer.append(file,outline_item=title)
    writer.add_metadata({'/Title':'CNC314-F26-P06 | Waste Management and Recycling | '+output})
    path=PDF_DIR / (output+'.pdf')
    writer.write(path)
    pages=PdfReader(path).pages
    assert len(pages)==expected_pages, f'Expected {expected_pages}, got {len(pages)}'
    for p in pages:
        assert sorted(round(float(d)*25.4/72) for d in (p.mediabox.width,p.mediabox.height))==list(mm)
    print(path,len(pages))
