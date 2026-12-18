#!/usr/bin/env python3
"""Three sustainability slides in the style of the team deck, to paste in place of its slide 25.

  python3 build_slides.py "MTP Team C.pptx" TeamC_Sustainability_Slides.pptx

Takes the theme, layout and shape style from the team deck (its slide 15 is the pattern) and
writes a new file that holds only these slides. Numbers: keep in step with build_report.js.
Positions are in points on a 960 x 540 slide."""
import re, sys, zipfile
from html import escape

SRC, OUT = sys.argv[1:3]
TEAL, DARK, GREY, CARD, RULE = '006D66', '152C38', '314E5B', 'F3F7F7', 'D6E4E5'
E = lambda v: int(round(v * 12700))
_id = [1000]

def rpr(size, color, bold, sub=False, tag='a:rPr'):
    return (f'<{tag} b="{int(bold)}" i="0" lang="en-US" sz="{int(size*100)}" u="none" cap="none" strike="noStrike"'
            f'{" baseline=%s" % chr(34) + "-25000" + chr(34) if sub else ""}><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/><a:sym typeface="Arial"/></{tag}>')

def runs(t, size, color, bold):
    out = []
    for i, part in enumerate(re.split(r'(?<=CO)2(?=e)', t)):  # CO2e with a real subscript
        if i: out.append(f'<a:r>{rpr(size, color, bold, True)}<a:t>2</a:t></a:r>')
        if part: out.append(f'<a:r>{rpr(size, color, bold)}<a:t>{escape(part, False)}</a:t></a:r>')
    return ''.join(out)

def para(t, size, color, bold, after=0):
    return (f'<a:p><a:pPr indent="0" lvl="0" marL="0" marR="0" rtl="0" algn="l"><a:lnSpc><a:spcPct val="100000"/></a:lnSpc>'
            f'<a:spcBef><a:spcPts val="0"/></a:spcBef><a:spcAft><a:spcPts val="{after*100}"/></a:spcAft><a:buNone/></a:pPr>'
            f'{runs(t, size, color, bold)}</a:p>')

def shape(name, x, y, w, h, paras='', fill=None, anchor='ctr'):
    _id[0] += 1
    f = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else '<a:noFill/>'
    tb = '' if fill else ' txBox="1"'
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{_id[0]}" name="{escape(name)}"/><p:cNvSpPr{tb}/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm>'
            f'<a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'{f}<a:ln><a:noFill/></a:ln></p:spPr><p:txBody><a:bodyPr anchor="{anchor}" lIns="0" tIns="0" rIns="0" bIns="0" wrap="square">'
            f'<a:noAutofit/></a:bodyPr><a:lstStyle/>{paras or "<a:p><a:endParaRPr lang=%sen-US%s/></a:p>" % (chr(34), chr(34))}</p:txBody></p:sp>')

def text(name, x, y, w, h, t, size, color=GREY, bold=False, anchor='ctr'):
    return shape(name, x, y, w, h, para(t, size, color, bold), anchor=anchor)

def head(title, sub):
    return (text('Section label', 52, 32, 855, 20, 'Sustainability', 12.75, TEAL, True)
            + text('Title', 52, 61, 855, 51, title, 36.75, DARK, True) + text('Subtitle', 52, 120, 855, 39, sub, 18))

def takeaway(y, left, right, h=68):
    return (shape('Takeaway card', 52, y, 855, h, fill=CARD) + text('Takeaway', 67, y + 6, 300, h - 12, left, 18.75, TEAL, True)
            + text('Takeaway text', 385, y + 6, 508, h - 12, right, 15.75))

def table(x, y, widths, rowh, rows):
    _id[0] += 1
    def cell(t, i, j):
        strong = i == 0 or j == 0 or t in ('Yes', 'Declared', 'Policy, RBA member')
        color = TEAL if (i and j and strong) else DARK if strong else GREY
        ln = ''.join(f'<a:{s} w="0"><a:noFill/></a:{s}>' for s in ('lnL', 'lnR', 'lnT'))
        fill = f'<a:solidFill><a:srgbClr val="{CARD}"/></a:solidFill>' if i == 0 else '<a:noFill/>'
        return (f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>{para(t, 15, color, strong)}</a:txBody><a:tcPr marL="{E(10)}" marR="{E(6)}" '
                f'marT="{E(4)}" marB="{E(4)}" anchor="ctr">{ln}<a:lnB w="12700"><a:solidFill><a:srgbClr val="{RULE}"/></a:solidFill></a:lnB>{fill}</a:tcPr></a:tc>')
    trs = ''.join(f'<a:tr h="{E(rowh)}">' + ''.join(cell(c, i, j) for j, c in enumerate(r)) + '</a:tr>' for i, r in enumerate(rows))
    return (f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{_id[0]}" name="Supplier table"/><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/>'
            f'</p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(sum(widths))}" cy="{E(rowh*len(rows))}"/>'
            f'</p:xfrm><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr firstRow="1"/><a:tblGrid>'
            + ''.join(f'<a:gridCol w="{E(w)}"/>' for w in widths) + f'</a:tblGrid>{trs}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>')

# ------------------------------------------------------------------ slide 1: footprint
s1 = head('Our project caused about 50 kg of CO2e', 'Our laptops and making the electronics account for most of it.')
for k, (lab, val, shown) in enumerate([('Our laptops', 24, '24 kg'), ('Making the two boxes', 22, '22 kg'),
                                       ('Air freight of parts', 7, '7 kg'), ('Running the boxes', 0.1, 'under 1 kg')]):
    y, w = 176 + 46 * k, max(val / 24 * 500, 3)
    s1 += text(f'Label {lab}', 52, y, 200, 32, lab, 17.25, DARK, True)
    s1 += shape(f'Bar {lab}', 262, y + 3, w, 26, fill=TEAL if k < 2 else '8FB9B6')
    s1 += text(f'Value {lab}', 262 + w + 10, y, 120, 32, shown, 18.75, TEAL if k < 2 else GREY, True)
s1 += takeaway(372, 'Use less electronics', 'Making one box emits as much as running it for thousands of hours. Fewer parts matter more than saving power.')
s1 += text('Footnote', 52, 452, 855, 28, 'Rough estimate based on assumptions, such as 150 hours of work per person. Travel is not included.', 15)
n1 = ['We estimated the carbon footprint of the whole project, and it is about 50 kilos of CO2. This is a rough number. It is based on assumptions, so we use it to compare the parts, not as an exact value.', 'The largest part is our own laptops, with about 24 kilos. We assumed 150 hours of work for each of the nine members, and we used the method from the sustainability class.', 'The second part is making the two boxes, about 22 kilos. Most of that is the Raspberry Pi.', 'Then we have 7 kilos for two small parcels that came by plane, one from China and one from the United States.', 'And running the boxes is less than one kilo. So for us, saving battery power changes very little. What really helps is using less electronics, and using it for longer.'], ['How did you get the 24 kilos? Nine people, 150 hours each, 18 grams per hour. The 18 grams come from the course slides: a 40 watt laptop, plus a share of making the laptop.', 'How much power does a box use? Between 2 and 3 watts. It is an estimate from the design. We did not measure it.', 'What is missing? Travel, spare parts, laboratory equipment and the AI assistants we used for coding, Claude and Codex. We had no way to measure them.', 'How many trees is that? Two or three elms growing for one year.']
r1 = ['Team C Sustainability Report, Table 1', 'https://www.raspberrypi.com/products/carbon-removal-credit/',
      'https://doi.org/10.1145/3757892.3757910', 'https://doi.org/10.1016/j.resconrec.2022.106606', 'GLEC Framework v3.2, air freight',
      'E. Vidal, Environmental, Social and Economic Impact Assessment, course slides, pp. 84–88']

# ------------------------------------------------------------------ slide 2: suppliers
s2 = head('We cannot trace most of our materials', 'What we found on the websites and in the documents of our suppliers.')
s2 += table(52, 170, [225, 200, 215, 215], 29, [
    ['Supplier', 'Sustainability report', 'RoHS', 'Responsible minerals'],
    ['Raspberry Pi (computer)', 'Yes', 'Declared', 'Not found'],
    ['Nordic (radio chip)', 'Yes', 'Not checked', 'Policy, RBA member'],
    ['Ebyte (radio module)', 'Not found', 'Claimed, no certificate', 'Not found'],
    ['Pololu (power boards)', 'Not found', 'Declared', 'Not found'],
    ['IKEA (container)', 'Yes', 'Not applicable', 'Not checked'],
    ['Generic small parts', 'Not found', 'Not requested', 'Not found']])
s2 += takeaway(398, 'In a commercial project', 'We would ask for a RoHS declaration and a minerals report before comparing prices.')
n2 = ['Then we looked at who makes our parts. The question was whether we can assure that our materials are safe and responsibly sourced. The honest answer is no, not for most of them.', 'For hazardous materials it is better. The Raspberry Pi and the power boards are declared RoHS compliant, so substances like lead and mercury are limited.', 'For minerals, only Nordic, who makes the radio chip, has a clear policy. Nordic also belongs to the Responsible Business Alliance.', 'For the small parts that we bought in a shop, we do not even know the manufacturer.', 'In a commercial project we would do it the other way round. First we would ask for these documents, and then we would compare prices.'], ['What is RoHS? The European directive that limits dangerous substances in electronics, such as lead, mercury and cadmium.', 'Does “not found” mean that the supplier does nothing? No. It only means that we did not find it in our search.', 'Are the Nordic minerals conflict-free? Nordic states it as a goal, so we cannot guarantee it.']
r2 = ['Team C Sustainability Report, Table 2', 'https://www.raspberrypi.com/sustainability/', 'https://www.raspberrypi.com/products/raspberry-pi-3-model-a-plus/',
      'https://nordicsemi.com/Corporate-Social-Responsibility/Policies-and-Statements/Conflict-Minerals', 'https://www.pololu.com/product/2891 and https://www.pololu.com/product/5388',
      'https://www.ikea.com/global/en/our-business/reports/sustainability-reporting']

# ------------------------------------------------------------------ slide 3: keep / change
s3 = head('What we would keep and what we would change', 'One decision to keep and one to change for each part of the assessment.')
for k, (dim, keep, change) in enumerate([
    ('Environmental', 'Modules that unplug, and parts that can be soldered by hand.',
     'Use a smaller computer. Making a Pico emits less than 1 kg of CO2e, against about 7 kg for our Raspberry Pi.'),
    ('Economic', 'A lab-milled board and a local shop. One box costs €146, close to our €148 estimate.',
     'Ask the lab for its limits first. We designed three carrier boards to build one.'),
    ('Social', 'Sharing our Network Mode protocol with other teams, and public code and designs.',
     'Check who makes our parts. We do not know the working conditions behind most of them.')]):
    x = 52 + k * 290.5
    s3 += shape(f'{dim} card', x, 176, 274, 292, fill=CARD)
    s3 += text(dim, x + 18, 190, 238, 30, dim, 21, DARK, True)
    s3 += text(f'{dim} keep label', x + 18, 230, 238, 22, 'Keep', 16, TEAL, True)
    s3 += text(f'{dim} keep', x + 18, 254, 238, 76, keep, 16, anchor='t')
    s3 += text(f'{dim} change label', x + 18, 340, 238, 22, 'Change', 16, TEAL, True)
    s3 += text(f'{dim} change', x + 18, 364, 238, 96, change, 16, anchor='t')
n3 = ['To finish, for each part of the assessment, this is one thing we would keep and one we would change.', 'Environmental. We would keep the modular design, because a broken part can be replaced without throwing away the box. We would change the computer. The Raspberry Pi is more powerful than we need, and making a smaller board like the Pico emits much less.', 'Economic. Milling the board at the university and buying in a local shop kept the price at 146 euros, close to our estimate. But we designed three boards to build one. We should have asked the laboratory for its limits first.', 'Social. We shared our network protocol with the other teams, and our code and designs are public. What we would change is to check who makes our parts, because we do not know their working conditions.', 'And for us as a team, the main lesson is that management tools are great, but competence and skills matter more.'], ['Why did you use the Raspberry Pi? It let us use Linux and Python, so the software was faster to develop.', 'Are the Pico and Raspberry Pi figures comparable? Only approximately, because they come from different sources.', 'Is the design cradle to cradle? No. It can be repaired and taken apart, but it is not made from recycled material.', 'What waste did you create? One board was milled again, one was never used, one SD card failed after the drop test, and one flex antenna broke when it was peeled off the box wall too quickly. One box stays with the professors. From the other we will reuse the Raspberry Pi, and the components can be desoldered.']
r3 = ['Team C Sustainability Report, Economic and Social sections', 'Team C final bill of materials, 13 December 2026',
      'https://github.com/SantiBarrios2002/mtp-f26-teamc', 'https://github.com/sofiavaleero/MTP-Protocol-NM']

# ------------------------------------------------------------------ package
z = zipfile.ZipFile(SRC); parts = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
slide, notes = parts['ppt/slides/slide15.xml'].decode(), parts['ppt/notesSlides/notesSlide15.xml'].decode()
sps = re.findall(r'<p:sp>.*?</p:sp>', slide, re.S)
rule, num = sps[-2], sps[-1]                          # thin rule and slide number, as in the deck
pre, post = slide[:slide.index('<p:sp>')], slide[slide.rindex('</p:sp>') + 7:]

def notepara(t, size=12, bold=False, bullet=False):
    f = '<a:latin typeface="Arial"/><a:ea typeface="Arial"/><a:cs typeface="Arial"/><a:sym typeface="Arial"/>'
    b = 'indent="-114300" lvl="0" marL="228600"' if bullet else 'indent="0" lvl="0" marL="0"'
    ch = '<a:buChar char="•"/>' if bullet else '<a:buNone/>'
    body = f'<a:r><a:rPr b="{int(bold)}" lang="en-US" sz="{size*100}">{f}</a:rPr><a:t>{escape(t, False)}</a:t></a:r>' if t else ''
    return f'<a:p><a:pPr {b} rtl="0" algn="l">{ch}</a:pPr>{body}</a:p>'

def mknotes(n, r):
    say, ask = n
    ps = (notepara('What to say', bold=True) + ''.join(notepara(t) + notepara('') for t in say)
          + notepara('If someone asks', bold=True) + ''.join(notepara(t, bullet=True) for t in ask) + notepara('')) + notepara('Sources', bold=True) + ''.join(notepara(t, 10, bullet=True) for t in r)
    i = notes.index('type="body"'); a = notes.index('<a:lstStyle/>', i) + len('<a:lstStyle/>'); b = notes.index('</p:txBody>', i)
    return notes[:a] + ps + notes[b:]

KEEP = ['slide14', 'slide15', 'slide16']
for k, (s, n, r) in zip(KEEP, [(s1, n1, r1), (s2, n2, r2), (s3, n3, r3)]):
    parts[f'ppt/slides/{k}.xml'] = (pre + s + rule + num + post).encode()
    parts[f'ppt/notesSlides/notesS{k[1:]}.xml'] = mknotes(n, r).encode()

rels = parts['ppt/_rels/presentation.xml.rels'].decode(); pres = parts['ppt/presentation.xml'].decode(); ct = parts['[Content_Types].xml'].decode()
for rel in re.findall(r'<Relationship [^>]*?/>', rels):
    m = re.search(r'Target="[^"]*slides/(slide\d+)\.xml"', rel)
    if m and m[1] not in KEEP:
        rid = re.search(r'\bId="([^"]*)"', rel)[1]
        rels = rels.replace(rel, ''); pres = re.sub(rf'<p:sldId [^>]*r:id="{rid}"[^>]*/>', '', pres)
        for name in (f'ppt/slides/{m[1]}.xml', f'ppt/slides/_rels/{m[1]}.xml.rels', f'ppt/notesSlides/notesS{m[1][1:]}.xml', f'ppt/notesSlides/_rels/notesS{m[1][1:]}.xml.rels'):
            parts.pop(name, None); ct = re.sub(rf'<Override [^>]*PartName="/{re.escape(name)}"[^>]*/>', '', ct)
# drop the Google Slides round-trip metadata (it describes the full deck)
rels = re.sub(r'<Relationship [^>]*Target="metadata"[^>]*/>', '', rels); parts.pop('ppt/metadata', None)
ct = re.sub(r'<Override [^>]*PartName="/ppt/metadata"[^>]*/>', '', ct); pres = re.sub(r'<p:extLst>.*?</p:extLst>', '', pres, flags=re.S)
parts['ppt/_rels/presentation.xml.rels'], parts['ppt/presentation.xml'], parts['[Content_Types].xml'] = rels.encode(), pres.encode(), ct.encode()
# drop media that no remaining part uses
allrels = ' '.join(v.decode() for n, v in parts.items() if n.endswith('.rels'))
for n in [n for n in parts if n.startswith('ppt/media/') and n.split('/')[-1] not in allrels]: del parts[n]
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as o:
    for n in sorted(parts, key=lambda n: n != '[Content_Types].xml'): o.writestr(n, parts[n])
print(OUT, len(parts), 'parts')
