"""Edit a copy of the original OOXML package, retaining styles and page settings."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import re
import zipfile
from lxml import etree as E
import pandas as pd

WORK = Path('docs/reference-revision-2026-09-09')
DATA = Path('archive/reference_revision_20260909')
FIG = Path('docs/figures/reference-revision-2026-09-09')
SOURCE = next(p for p in Path('docs').glob('*Reference*.docx') if '재실험반영' not in p.name)
DEST = Path('docs/전준혁_LADE_수정본(Reference_재실험반영).docx')
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS = {'w': W}


def q(name):
    return '{'+W+'}'+name


def text(element):
    return ''.join(element.xpath('.//w:t/text()', namespaces=NS))


def replace_text(p, value):
    """Preserve paragraph properties and the original text run's formatting."""
    runs = p.findall('w:r', NS)
    template = next((r for r in runs if r.find('w:t', NS) is not None),
                    runs[0] if runs else None)
    props = deepcopy(template.find('w:rPr', NS)) if template is not None else None
    drawings = []
    for r in runs:
        if r.find('.//w:drawing', NS) is not None:
            keep = deepcopy(r)
            for t in keep.findall('.//w:t', NS):
                t.getparent().remove(t)
            drawings.append(keep)
    for child in list(p):
        if child.tag != q('pPr'):
            p.remove(child)
    r = E.SubElement(p, q('r'))
    if props is not None:
        r.append(props)
    for i, line in enumerate(value.split('\n')):
        if i:
            E.SubElement(r, q('br'))
        t = E.SubElement(r, q('t'))
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        t.text = line
    for drawing in drawings:
        # Preserve the source drawing and its dimensions; separate text with a line break.
        br = E.SubElement(p, q('r'));E.SubElement(br, q('br'))
        p.append(drawing)


def paragraph(template, value):
    p = deepcopy(template)
    for d in p.findall('.//w:drawing', NS):
        d.getparent().remove(d)
    replace_text(p, value)
    return p


def fill_table(table, values):
    templates = list(table.findall('w:tr', NS))
    for row in templates:
        table.remove(row)
    for i, data in enumerate(values):
        row = deepcopy(templates[0] if i == 0 else templates[min(i, len(templates)-1)])
        cells = row.findall('w:tc', NS)
        assert len(cells) == len(data), (len(cells), len(data))
        for cell, value in zip(cells, data):
            ps = cell.findall('w:p', NS)
            for p in ps[1:]:
                cell.remove(p)
            replace_text(ps[0], str(value))
        trpr = row.find('w:trPr', NS)
        if trpr is None:
            trpr = E.Element(q('trPr'));row.insert(0, trpr)
        if trpr.find('w:cantSplit', NS) is None:
            E.SubElement(trpr, q('cantSplit'))
        if i == 0 and trpr.find('w:tblHeader', NS) is None:
            E.SubElement(trpr, q('tblHeader'))
        table.append(row)


def main():
    with zipfile.ZipFile(SOURCE) as z:
        original = {name: z.read(name) for name in z.namelist()}
    root = E.fromstring(original['word/document.xml'])
    body = root.find('w:body', NS)
    blocks = list(body)
    original_section = E.tostring(blocks[-1])
    original_props = {i: E.tostring(b.find('w:pPr', NS))
                      for i, b in enumerate(blocks) if b.find('w:pPr', NS) is not None}
    replacements = {int(n): t.strip() for n, t in re.findall(
        r'\[B(\d+)\]\n(.*?)(?=\n\[B\d+\]|\Z)',
        (WORK/'replacement-text.txt').read_text(), flags=re.S)}
    sens = pd.read_csv(DATA/'threshold_summary.csv').set_index(['target','model'])
    pu_h, pu_x = sens.loc[('pickup','hist_gradient_boosting')], sens.loc[('pickup','xgboost')]
    de_h, de_x = sens.loc[('delivery','hist_gradient_boosting')], sens.loc[('delivery','xgboost')]
    replacements[62] = (
        f'집하의 일 단위에서는 HGB의 {pu_h.negative_rate*100:.1f}% 조합과 '
        f'XGBoost의 {pu_x.negative_rate*100:.1f}% 조합에서 binary가 raw보다 낮은 평균 MAE를 보였다. '
        f'평균 ΔMAE는 각각 {pu_h.mean_delta:.3f}, {pu_x.mean_delta:.3f}이었다. '
        'HGB에서 불리했던 8개 조합은 모두 고온 기준 30°C와 운량 기준 90%를 포함했으며 '
        f'가장 큰 악화는 {pu_h.worst_delta:.3f}이었다. 따라서 집하의 일 단위에서 관찰된 방향은 '
        '정해진 후보 grid 전반에서 대체로 유지되었다. 배송에서는 모델별 차이가 컸다. '
        f'HGB의 {de_h.negative_rate*100:.1f}% 조합과 XGBoost의 {de_x.negative_rate*100:.1f}% 조합에서 '
        f'binary가 raw보다 낮은 MAE를 보였으며, 평균 ΔMAE는 각각 {de_h.mean_delta:+.3f}, '
        f'{de_x.mean_delta:+.3f}이었다. XGBoost에서도 5개 조합은 raw보다 불리하였고 '
        f'최대 ΔMAE는 {de_x.worst_delta:+.3f}이었다. 배송에 대한 결과는 binary의 우위를 '
        '모든 모델과 임계값에 일반화할 수 없음을 보여준다.')
    importance = pd.read_csv(DATA/'joint_group_importance_summary.csv').set_index(
        ['target','model','group'])
    val = lambda t,m,g: importance.loc[(t,m,g),'importance_mean']
    replacements[72] = (
        f'집하의 일 단위 XGBoost에서 binary weather 그룹의 평균 중요도는 '
        f'{val("pickup","xgboost","binary_weather"):.3f}으로 양수였다. '
        '이는 해당 그룹을 교란했을 때 test MAE가 증가했음을 뜻한다. '
        f'다만 수요 이력의 {val("pickup","xgboost","history"):.3f}보다 훨씬 작았으며, '
        f'HGB의 binary weather 중요도는 {val("pickup","hist_gradient_boosting","binary_weather"):.3f}이었다. '
        '배송에서는 두 모델 모두 binary와 raw weather 그룹의 평균 중요도가 음수였다. '
        '이 결과만으로 날씨가 해롭다고 판단할 수는 없지만, 모든 조건에서 일관된 양의 중요도가 '
        '확인된 것도 아니다. 또한 평균값의 작은 부호 차이는 통계적 유의성을 의미하지 않는다.')
    for i, value in replacements.items():
        assert '{{' not in value
        replace_text(blocks[i], value)

    # Add reproducibility details as ordinary body paragraphs with the source style.
    split_text = (
        '집하의 최종 입력은 history 결측 제거 후 2020-05-08부터 시작하고, 배송은 기상 자료의 '
        '범위에 따라 2020-05-01부터 시작한다. 일 단위 집하의 training/validation/test 기간은 '
        '각각 05-08–09-07, 09-08–10-04, 10-05–10-31이며 행 수는 15,646/3,645/3,644이다. '
        '배송의 일 단위는 각각 05-01–09-05, 09-06–10-03, 10-04–10-31이며 '
        '19,540/4,619/4,630행이다. 모든 날짜는 2020년을 의미한다.')
    short_text = (
        '30분·1시간 과제도 각 과제의 고유 timestamp에 같은 분할 비율을 적용하였다. '
        '집하 30분의 validation과 test 시작은 각각 09-08 23:30, 10-05 11:30이고, '
        '집하 1시간은 09-08 23:00, 10-05 11:00이다. 배송 30분은 09-06 19:00, '
        '10-04 09:30이며 배송 1시간은 09-06 19:00, 10-04 09:00이다. 경계 timestamp는 '
        '뒤 구간에 포함한다. Training/validation/test 행 수는 집하 30분 '
        '754,637/171,720/170,522, 집하 1시간 377,281/85,860/85,363, 배송 30분 '
        '940,725/218,546/218,491, 배송 1시간 470,398/109,190/109,344이다.')
    split_pars = [paragraph(blocks[24], split_text), paragraph(blocks[24], short_text)]

    # Existing tables retain table properties, grid widths, cell and paragraph styles.
    fill_table(blocks[30], [
        ['Target','Aggregation\nintervals','Event\ntimestamp','Raw events',
         'Source spatial\ncoverage','Final modeling\nrows'],
        ['Pickup','30 min / 1 h / 1 day','pickup_time','6,136,147',
         '5 cities; 135 regions;\n24,536 AOIs','1,096,879 /\n548,504 / 22,935'],
        ['Delivery','30 min / 1 h / 1 day','delivery_time','4,514,661',
         '5 cities; 168 regions;\n60,150 AOIs','1,377,762 /\n688,932 / 28,789']])
    fill_table(blocks[36], [
        ['Hourly indicator','Raw variable','Rule','State'],
        ['is_rainy','Precipitation','> 0 mm (hourly)','강수'],
        ['is_heavy_rain','Precipitation','≥ 5 mm (hourly)','강한 강수'],
        ['is_hot','Temperature','> 30°C','고온'],
        ['is_humid','Relative humidity','≥ 80%','고습'],
        ['is_windy','Wind speed','≥ 20 km/h','강풍'],
        ['is_cloudy','Cloud cover','≥ 80%','높은 운량']])
    fill_table(blocks[50], [
        ['Hourly indicator','Threshold candidates'],
        ['Heavy rain','3, 5, 8 mm (hourly)'],['Hot','28, 30, 32°C'],
        ['Humid','75, 80, 85%'],['Windy','15, 20, 25 km/h'],['Cloudy','70, 80, 90%']])
    threshold_table = [['Target','Model','Runs','Binary\nover raw','Mean\nΔMAE',
                        'Median\nΔMAE','Best / Worst\nΔMAE']]
    importance_table = [['Target','Model','History','Categorical\nID','Calendar',
                         'Binary-derived\nweather','Raw numeric\nweather']]
    for target in ['pickup','delivery']:
        for model, label in [('hist_gradient_boosting','HGB'),('xgboost','XGBoost')]:
            row = sens.loc[(target,model)]
            threshold_table.append([target.title(),label,'243',
                                    f'{100*row.negative_rate:.1f}%',f'{row.mean_delta:+.3f}',
                                    f'{row.median_delta:+.3f}',
                                    f'{row.best_delta:+.3f} / {row.worst_delta:+.3f}'])
            importance_table.append([target.title()+' 1 day',label]+[
                f'{val(target,model,g):.3f}' for g in ['history','categorical_id','calendar',
                                                     'binary_weather','raw_numeric_weather']])
    fill_table(blocks[60],threshold_table)
    fill_table(blocks[73],importance_table)
    main_table = deepcopy(blocks[73])
    matrix = pd.read_csv(DATA/'main_matrix_summary.csv')
    values = [['Target','Interval','Model','None\nMAE','Raw\nMAE','Binary\nMAE',
               'Raw + binary\nMAE']]
    for target in ['pickup','delivery']:
        for interval, label in [(30,'30 min'),(60,'1 h'),(1440,'1 day')]:
            for model, ml in [('hist_gradient_boosting','HGB'),('xgboost','XGBoost')]:
                selected = matrix[(matrix.target==target)&(matrix.interval_minutes==interval)
                                  &(matrix.model==model)].set_index('representation')
                values.append([target.title(),label,ml]+[f'{selected.loc[r,"mae_mean"]:.4f}'
                    for r in ['none','raw_numeric','binary','raw_plus_binary']])
    fill_table(main_table,values)
    main_caption=paragraph(blocks[74],
        'Table 3. Test MAE averaged over seeds 42, 7, and 2024 for the four weather representations.')
    tab = pd.read_csv('archive/weather_binary_tabnet_stability_pickup_1440m/'
                      'metrics_summary.csv').set_index('weather_representation')
    fill_table(blocks[80], [['Representation','MAE mean','MAE SD','WAPE mean (%)','R² mean']]+[
        [rep,f'{tab.loc[rep,"mae_mean"]:.3f}',f'{tab.loc[rep,"mae_std"]:.3f}',
         f'{tab.loc[rep,"wape_mean"]:.3f}',f'{tab.loc[rep,"r2_mean"]:.4f}']
        for rep in ['binary','none','raw_numeric','raw_plus_binary']])
    paired=pd.read_csv('archive/weather_binary_tabnet_stability_pickup_1440m/hypothesis_tests.csv')
    fill_table(blocks[83], [['Comparison','Mean ΔMAE','Median ΔMAE','Negative rate']]+[
        [label,f'{paired[col].mean():+.3f}',f'{paired[col].median():+.3f}',
         f'{100*(paired[col]<0).mean():.1f}%'] for label,col in [
            ('binary − raw','binary_minus_raw_mae'),('binary − none','binary_minus_none_mae'),
            ('raw + binary − binary','raw_plus_binary_minus_binary_mae')]])

    # Correct the original bibliography and replace unverifiable/irrelevant records.
    refs={i:text(blocks[102+i]) for i in range(1,33)}
    refs[1]=refs[1].replace('Mining. https:', 'Mining, 5991–6002. https:')
    refs[3]=refs[3].replace('Yu, X., Peng, L., Zhu, Z., & Liu, Z.', 'Yu, X., Lan, A., & Mao, H.')
    refs[6]=refs[6].replace('ACM Computing Surveys.', 'ACM Computing Surveys, 57(5), Article 129.')
    refs[14]=refs[14].replace('84-96','84–90')
    refs[15]=refs[15].replace('Cardoso, T. N.','Cardoso, T.').replace('145, 332-343','144, 844–853').replace('2022.02.050','2022.02.039')
    refs[16]='[16] Open-Meteo. (n.d.). Historical Weather API. Retrieved September 9, 2026, from https://open-meteo.com/en/docs/historical-weather-api'
    refs[17]='[17] Scikit-learn developers. (n.d.). HistGradientBoostingRegressor. Scikit-learn 1.8 documentation. Retrieved September 9, 2026, from https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html'
    refs[18]=refs[18].replace('Conference 2024. ACM.','Conference 2024, 3022–3030. ACM.')
    refs[23]=refs[23].replace('Tan, Q., & Ma, Y.','Tan, Q., Ma, Y., Li, S., & Lee, S.-I.').replace('Conference 2024. ACM.','Conference 2024, 1482–1485. ACM.')
    refs[24]=refs[24].replace('Sastry, C. C., & Salunkhe, S.','Sastry, C. C., Salunkhe, S., & Cep, R.').replace('16, 1640','16, 4792')
    refs[25]='[25] Wang, C., Baratchi, M., Bäck, T., Hoos, H. H., Limmer, S., & Olhofer, M. (2022). Towards Time-Series Feature Engineering in Automated Machine Learning for Multi-Step-Ahead Forecasting. Engineering Proceedings, 18(1), 17. https://doi.org/10.3390/engproc2022018017'
    refs[26]=refs[26].replace('19, 100278','24, 100922').replace('2026.100278','2026.100922')
    refs[27]='[27] Cerqueira, V., Torgo, L., & Mozetič, I. (2020). Evaluating time series forecasting models: An empirical study on performance estimation methods. Machine Learning, 109, 1997–2028. https://doi.org/10.1007/s10994-020-05910-7'
    refs[28]=refs[28].replace('(2021)','(2022)').replace('223(1), 59-83','226(1), 139–154').replace('2020.11.011','2020.10.009')
    refs[29]=refs[29].replace('https://doi.org/10.48550/arXiv.2203.05556',
        'https://papers.neurips.cc/paper_files/paper/2022/file/9e9f0ffc3d836836ca96cbf8fe14b105-Paper-Conference.pdf')
    refs[30]=refs[30].replace('73(6), 1313-1329','73(5), 937–954')
    refs[31]=refs[31].replace('Sapientiae, Informatica.', 'Sapientiae, Informatica, 18, Article 13.')
    refs[32]+=' https://doi.org/10.48550/arXiv.2005.10111'
    removed={19,21}
    numbering={old:new for new,old in enumerate([i for i in range(1,33) if i not in removed],1)}
    reference_pars=[]
    for old,new in numbering.items():
        value=re.sub(r'^\[\d+\]',f'[{new}]',refs[old])
        replace_text(blocks[102+old],value)
        reference_pars.append(blocks[102+old])
    (WORK/'reference-number-map.json').write_text(json.dumps(numbering,indent=2))

    def remap(value):
        def match(m):
            numbers=[]
            for chunk in m.group(1).replace(' ','').split(','):
                nums=re.split('[–-]',chunk)
                numbers.extend(range(int(nums[0]),int(nums[1])+1) if len(nums)==2
                               else [int(nums[0])])
            assert not removed.intersection(numbers), (value,numbers)
            return '['+','.join(str(numbering[n]) for n in numbers)+']'
        return re.sub(r'\[([\d, –-]+)\]',match,value)
    for i,b in enumerate(blocks[:102]):
        if b.tag==q('p') and re.search(r'\[[\d, –-]+\]',text(b)):
            replace_text(b,remap(text(b)))

    # Reorder the results only; keep the original section hierarchy and templates.
    new_body=[]
    for i in range(42):
        new_body.append(blocks[i])
        if i==24:
            new_body.extend(split_pars)
    new_body.append(blocks[42])  # metrics belong in Experimental Design
    new_body.extend([blocks[45],blocks[46],blocks[63],blocks[47],main_table,main_caption,
                     blocks[43],blocks[44],blocks[64],blocks[65],blocks[66],blocks[67]])
    new_body.extend(blocks[48:63])
    new_body.extend(blocks[68:96])
    new_body.extend([blocks[97],blocks[98],blocks[99],blocks[102]])
    new_body.extend(reference_pars)
    new_body.append(blocks[-1])
    for b in list(body):
        body.remove(b)
    for b in new_body:
        body.append(b)
    # Remove resolved comments/proofing markers, leaving the original file untouched.
    for tag in ['commentRangeStart','commentRangeEnd','commentReference','proofErr']:
        for e in root.findall('.//w:'+tag,NS):
            e.getparent().remove(e)
    # Empty former editing spacers do not define the typography and can create blank pages.
    for p in list(body.findall('w:p',NS)):
        if not text(p).strip() and p.find('.//w:drawing',NS) is None:
            body.remove(p)
    changed_props=[]
    for i,props in original_props.items():
        if blocks[i] in body and E.tostring(blocks[i].find('w:pPr',NS)) != props:
            changed_props.append(i)
    assert not changed_props, changed_props
    assert '{{' not in text(root)
    # Clear editing highlights and prevent floating tables from wrapping captions.
    highlights = root.findall('.//w:highlight', NS)
    for marker in highlights:
        marker.getparent().remove(marker)
    floating_tables = root.findall('.//w:tblpPr', NS)
    for position in floating_tables:
        position.getparent().remove(position)
    # Keep each compact table with its following caption; retain cell typography.
    for table in body.findall('w:tbl', NS):
        for p in table.findall('.//w:p', NS):
            props = p.find('w:pPr', NS)
            if props is None:
                props = E.Element(q('pPr'));p.insert(0, props)
            if props.find('w:keepNext', NS) is None:
                E.SubElement(props, q('keepNext'))

    package=dict(original)
    package['word/document.xml']=E.tostring(root,xml_declaration=True,
                                            encoding='UTF-8',standalone=True)
    for source,figure in [(1,'fig1-framework'),(3,'fig2-preprocessing'),
                          (5,'fig3-absolute-performance'),(7,'fig4-baseline-effects'),
                          (9,'fig5-tabnet-importance')]:
        package[f'word/media/image{source}.png']=(FIG/f'{figure}.png').read_bytes()
        package[f'word/media/image{source+1}.svg']=(FIG/f'{figure}.svg').read_bytes()
    comment_parts={name for name in package if 'comments' in name.lower()
                   or name=='word/people.xml'}
    for name in comment_parts:
        package.pop(name)
    relname='word/_rels/document.xml.rels'
    rels=E.fromstring(package[relname])
    for rel in list(rels):
        if 'comments' in rel.get('Target','').lower() or rel.get('Target')=='people.xml':
            rels.remove(rel)
    package[relname]=E.tostring(rels,xml_declaration=True,encoding='UTF-8',standalone=True)
    types=E.fromstring(package['[Content_Types].xml'])
    for element in list(types):
        if element.get('PartName','').lstrip('/') in comment_parts:
            types.remove(element)
    package['[Content_Types].xml']=E.tostring(types,xml_declaration=True,
                                            encoding='UTF-8',standalone=True)
    with zipfile.ZipFile(DEST,'w',zipfile.ZIP_DEFLATED) as z:
        for name,content in package.items():
            z.writestr(name,content)
    audit=dict(source=str(SOURCE),output=str(DEST),
               source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
               output_sha256=hashlib.sha256(DEST.read_bytes()).hexdigest(),
               paragraph_properties_changed=changed_props,
               layout_adjustments={'editing_highlights_removed':len(highlights),
                                   'floating_tables_changed_to_inline':len(floating_tables),
                                   'table_rows_kept_with_caption':True},
               styles_byte_identical=package['word/styles.xml']==original['word/styles.xml'],
               section_properties_identical=original_section==E.tostring(body[-1]),
               references=len(reference_pars),tables=len(body.findall('w:tbl',NS)),
               drawings=len(root.findall('.//w:drawing',NS)))
    (WORK/'format-preservation.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
    markdown=[]
    for b in body:
        if b.tag==q('tbl'):
            rows=[' | '.join(text(c).replace('\n',' ') for c in row.findall('w:tc',NS))
                  for row in b.findall('w:tr',NS)]
            markdown.extend(['| '+rows[0]+' |','| '+' | '.join(['---']*len(
                b.find('w:tr',NS).findall('w:tc',NS)))+' |']+['| '+r+' |' for r in rows[1:]])
        elif b.tag==q('p'):
            markdown.append(text(b))
        markdown.append('')
    (WORK/'revised-manuscript.md').write_text('\n'.join(markdown))
    print(json.dumps(audit,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
