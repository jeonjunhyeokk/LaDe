"""Create page contact sheets and layout evidence from the Word-exported PDF."""
from pathlib import Path
import json
import pymupdf
from PIL import Image, ImageDraw

work = Path('docs/reference-revision-2026-09-09')
pdf = next(Path('docs').glob('*Reference*.pdf'))
doc = pymupdf.open(pdf)
out = work/'render';out.mkdir(exist_ok=True)
for stale in out.glob('contact-*.png'):
    stale.unlink()
for start in range(0,len(doc),6):
    canvas = Image.new('RGB',(1260,1300),'#bbbbbb')
    draw = ImageDraw.Draw(canvas)
    for k,index in enumerate(range(start,min(start+6,len(doc)))):
        pix = doc[index].get_pixmap(matrix=pymupdf.Matrix(.65,.65))
        im = Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
        im.thumbnail((410,620))
        x,y = (k%3)*420,(k//3)*650+25
        canvas.paste(im,(x,y));draw.text((x+10,y-20),f'Page {index+1}',fill='black')
    canvas.save(out/f'contact-{start+1}.png')
report = []
for index,page in enumerate(doc):
    content = page.get_text()
    report.append(dict(page=index+1,characters=len(content),
                       table_captions=[line for line in content.splitlines() if line.startswith('Table ')],
                       figure_captions=[line for line in content.splitlines() if line.startswith('Fig. ')]))
(work/'pdf-page-check.json').write_text(json.dumps(dict(pdf=str(pdf),pages=len(doc),page_details=report),ensure_ascii=False,indent=2))
print('Rendered',len(doc),'pages')
