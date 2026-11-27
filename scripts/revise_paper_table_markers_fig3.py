"""Remove table keep-next markers and the redundant absolute-MAE figure."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from copy import deepcopy
import hashlib
import json
import re
from lxml import etree as E

SOURCE = Path('docs/전준혁_LADE_수정본(Reference_재실험반영).docx')
DEST = Path('docs/전준혁_LADE_수정본(Reference_표그림수정).docx')
OUT = Path('docs/reference-layout-revision-2026-09-09')
NS = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
      'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
W = '{'+NS['w']+'}'


def text(p):
    return ''.join(p.xpath('.//w:t/text()',namespaces=NS))


def replace(p,value):
    assert p.find('.//w:drawing',NS) is None
    template = next((r for r in p.findall('w:r',NS) if r.find('w:t',NS) is not None),None)
    props = deepcopy(template.find('w:rPr',NS)) if template is not None else None
    for child in list(p):
        if child.tag != W+'pPr':
            p.remove(child)
    run=E.SubElement(p,W+'r')
    if props is not None:
        run.append(props)
    node=E.SubElement(run,W+'t');node.text=value
    node.set('{http://www.w3.org/XML/1998/namespace}space','preserve')


def main():
    OUT.mkdir(exist_ok=True)
    digest=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    with ZipFile(SOURCE) as z:
        package={name:z.read(name) for name in z.namelist()}
    root=E.fromstring(package['word/document.xml'])
    body=root.find('w:body',NS)
    original_tables=[E.tostring(t) for t in body.findall('w:tbl',NS)]
    count=0
    for p in body.findall('.//w:tbl//w:p',NS):
        for node in p.findall('w:pPr/w:keepNext',NS):
            node.getparent().remove(node);count+=1
    caption=next(p for p in body.findall('w:p',NS) if text(p).startswith('Fig. 3.'))
    figure=caption.getprevious()
    assert figure.find('.//w:drawing',NS) is not None and not text(figure).strip()
    image_relationships={e.get('{'+NS['r']+'}embed') for e in figure.iter()
                         if e.get('{'+NS['r']+'}embed')}
    body.remove(figure);body.remove(caption)
    changes=[]
    for p in body.findall('w:p',NS):
        before=text(p)
        after=before.replace('Table 3과 Fig. 3은','Table 3은')
        after=after.replace('Fig. 3은 MAE의 절대값을, Fig. 4는',
                            'Table 3은 MAE의 절대값을, Fig. 4는')
        after=re.sub(r'Fig\. ([45])',lambda m:'Fig. '+str(int(m[1])-1),after)
        after=after.replace('Fig. 3는','Fig. 3은')
        if before!=after:
            replace(p,after);changes.append(dict(before=before,after=after))
    relpath='word/_rels/document.xml.rels'
    relroot=E.fromstring(package[relpath])
    removed_media=[]
    for rel in list(relroot):
        if rel.get('Id') in image_relationships:
            target='word/'+rel.get('Target')
            removed_media.append(target);package.pop(target,None);relroot.remove(rel)
    package[relpath]=E.tostring(relroot,xml_declaration=True,encoding='UTF-8',standalone=True)
    types=E.fromstring(package['[Content_Types].xml'])
    for entry in list(types):
        if entry.get('PartName','').lstrip('/') in removed_media:
            types.remove(entry)
    package['[Content_Types].xml']=E.tostring(types,xml_declaration=True,encoding='UTF-8',standalone=True)
    package['word/document.xml']=E.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
    # Table content and formatting are identical after excluding only keepNext.
    for original,current in zip(original_tables,body.findall('w:tbl',NS)):
        previous=E.fromstring(original)
        for node in previous.findall('.//w:keepNext',NS):
            node.getparent().remove(node)
        assert E.tostring(previous)==E.tostring(current)
    assert not body.findall('.//w:tbl//w:keepNext',NS)
    assert len(body.findall('w:tbl',NS))==8
    assert len(body.findall('.//w:drawing',NS))==4
    captions=[text(p) for p in body.findall('w:p',NS) if re.match(r'Fig\. \d+\.',text(p))]
    assert [int(re.match(r'Fig\. (\d+)',c)[1]) for c in captions]==[1,2,3,4]
    assert 'Fig. 5' not in text(body)
    with ZipFile(DEST,'w',ZIP_DEFLATED) as z:
        for name,data in package.items():
            z.writestr(name,data)
    assert digest==hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    report=dict(source=str(SOURCE),destination=str(DEST),source_unchanged=True,
                source_sha256=digest,output_sha256=hashlib.sha256(DEST.read_bytes()).hexdigest(),
                table_keep_next_removed=count,tables=8,figures=4,
                table_values_and_other_formatting_unchanged=True,
                removed_media=removed_media,updated_paragraphs=changes)
    (OUT/'changes.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!='updated_paragraphs'},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
