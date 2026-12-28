"""Check static and variable prose faces and the fixed 2:1 grid of Jakeho Code."""
from string import ascii_letters, digits, punctuation
from zipfile import ZipFile
from unicodedata import normalize

import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib.sfnt import calcChecksum
from fontTools.varLib.instancer import instantiateVariableFont, OverlapMode

from PIL import ImageFont

from sources.formal_roman import EXTRA, LATIN, MARKS
from .build import VERSION, WIDTH, CELL, CODE_WEIGHTS, OUT, OUTPUT, load, output_path, verify_approved
from .fitting import CELL as DRAWING_CELL, HANGUL
from .fonts import all_operators
from .lettering import ROOT, BASE, STYLES, WEIGHTS, KOREAN, shaped

BLOCKS=''.join(chr(cp) for cp in range(0xac00,0xd7a4))
DECOMPOSED=normalize('NFD',BLOCKS)
OFF={'liga':False,'calt':False}
SAMPLES=[
    'Hello, Seoul! 0123456789', '한글은 얼마나 잘 써지나요?', '1.23 / 11:11 08:28',
    'if (x !== 0 && y >= 1) return true;', 'const pick = (i) => names[i] ?? "guest";',
    '우리의 2026년 겨울, 서울에서 만나요.', 'www.jakeho.dev / 0xABCD', 'Hi, 한글! 日本語 漢字',
    'Use the web features explorer to discover new features and APIs and stay up-to-date with changes.',
    'iiii WWWW 1111 8888', 'Adjust the base size used for ChatGPT', 'a = (b) => b === 1;',
    '1 + 2 = 3', '한글 입력 테스트', 'console.log("Hello, world!");',
]


def read(family,weight):
    path=output_path(family,weight)
    data=path.read_bytes()
    assert calcChecksum(data)==0xb1b0afba
    f=load(path)
    n=f['name']
    label=WEIGHTS[weight or 400]
    assert n.getDebugName(1)==n.getDebugName(16)=='Jakeho '+family
    assert n.getDebugName(2)==n.getDebugName(17)==label
    assert n.getDebugName(5)=='Version '+VERSION
    assert n.getDebugName(6)=='Jakeho'+family+'-'+label
    assert 'NAVER' in n.getDebugName(0) and 'Open Font License' in n.getDebugName(13)
    assert n.getDebugName(3)==VERSION+';NONE;Jakeho'+family+'-'+label
    assert all(rec.toUnicode()=='Jakeho '+family for rec in n.names if rec.nameID in (1,16))
    assert all(rec.toUnicode()==label for rec in n.names if rec.nameID in (2,17))
    assert round(f['head'].fontRevision,3)==float(VERSION)
    assert f['OS/2'].usWeightClass==(weight or 400)
    assert f['post'].isFixedPitch==(family=='Code')
    assert (f['OS/2'].panose.bProportion==9)==(family=='Code')
    if weight is None:
        assert [a.axisTag for a in f['fvar'].axes]==['wght']
        for inst in f['fvar'].instances:
            style=WEIGHTS[inst.coordinates['wght']]
            assert n.getDebugName(inst.postscriptNameID)=='Jakeho'+family+'-'+style
            assert n.getDebugName(inst.subfamilyNameID)==style
        assert [inst.coordinates['wght'] for inst in f['fvar'].instances]==list(WEIGHTS)
    else:
        assert not {'fvar','gvar','HVAR','STAT'}&set(f.keys())
    return f,hb.Font(hb.Face(data))


def width(h,text,features=None):
    return sum(a for _,a in shaped(h,text,features))


def check_layout(f,h,code,ops):
    syllables=shaped(h,BLOCKS)
    assert syllables==shaped(h,DECOMPOSED) and len(set(syllables))==11172
    assert all(i and a==(2*CELL if code else HANGUL) for i,a in syllables)
    for ch in ascii_letters+digits+' '+punctuation:
        adv=h.get_glyph_h_advance(h.get_nominal_glyph(ord(ch)))
        assert adv==(CELL if code else WIDTH.get(ch,DRAWING_CELL)),ch
    assert shaped(h,'0')!=shaped(h,'0',{'cv01':True})
    assert width(h,'0')==width(h,'0',{'cv01':True})
    assert len(ops)==112
    for n,s in ops.items():
        run=shaped(h,s)
        assert run!=shaped(h,s,OFF) and f.getGlyphID(n)==run[-1][0]
        total=width(h,s)
        assert total==width(h,s,OFF),(s,total,width(h,s,OFF))
        offset=0
        for gid,advance in run:
            ext=h.get_glyph_extents(gid)
            if ext and ext.width:
                assert 0<=offset+ext.x_bearing<offset+ext.x_bearing+ext.width<=total,(s,ext)
            offset+=advance
    for s in SAMPLES:
        assert width(h,s)==width(h,s,OFF),(s,width(h,s),width(h,s,OFF))


def check_code(weight):
    f,h=read('Code',weight)
    assert bool(f['head'].macStyle & 1)==(weight==700)
    assert (f['OS/2'].fsSelection & 96)==(32 if weight==700 else 64)
    ref=load(BASE)
    cmap=f.getBestCmap()
    assert cmap==ref.getBestCmap()
    assert set(a for a,_ in f['hmtx'].metrics.values())=={0,CELL,2*CELL}
    for cp,name in cmap.items():
        assert f['hmtx'][name][0]==ref['hmtx'][name][0],hex(cp)
    assert f.reader['GSUB']==ref.reader['GSUB']
    ops=all_operators(f,output_path('Code',weight).read_bytes())
    check_layout(f,h,True,ops)
    for s in ('iiii','WWWW','1111','8888','한글','東京','漢字','あい','A한1','=>=='):
        assert width(h,s)==4*CELL
    daily=load(output_path('Daily',weight))
    for cp in KOREAN:
        n=cmap[cp]
        a,b=daily['glyf'][n],f['glyf'][n]
        delta=(2*CELL-HANGUL)//2
        assert [(c.glyphName,c.x+delta,c.y) for c in a.components]==[(c.glyphName,c.x,c.y) for c in b.components]
    print('Code',WEIGHTS[weight],'matches D2Coding on',len(cmap),'mapped widths and',len(ops),'coding ligatures.',flush=True)
    return [a for a,_ in f['hmtx'].metrics.values()]


def check_code_pair():
    regular,bold=[check_code(w) for w in CODE_WEIGHTS]
    assert regular==bold
    for size in (14,20,48):
        faces=[ImageFont.truetype(str(output_path('Code',w)),size) for w in CODE_WEIGHTS]
        for text in ('Hello World','0123456789','한글 코드','漢字','かな','=> && !==',*SAMPLES):
            assert faces[0].getlength(text)==faces[1].getlength(text),(text,size)
            ink=[sum(face.getmask(text,mode='L')) for face in faces]
            assert ink[1]>ink[0]>0,(text,size,ink)
    print('Code Bold draws heavier strokes with identical advances.',flush=True)


def check_formal(vf, ops):
    """Detect mismatched counters and strokes between the three named weights."""
    class ContourAreas(AreaPen):
        def __init__(self, glyphs):
            super().__init__(glyphs)
            self.areas = []

        def _closePath(self):
            super()._closePath()
            self.areas.append(self.value)
            self.value = 0

    cm = vf.getBestCmap()
    g = vf['glyf']
    names = {part.glyphName for cp in KOREAN for part in g[cm[cp]].components}
    names.update(cm[ord(c)] for c in LATIN | MARKS | EXTRA)
    names.update(ops)
    before = {}
    for weight in (100, 250, 400, 550, 700):
        glyphs = vf.getGlyphSet(location={'wght': weight})
        for name in names:
            pen = ContourAreas(glyphs)
            glyphs[name].draw(pen)
            assert -sum(pen.areas) > 0, (name, weight)
            if name in before:
                previous = before[name]
                assert sum(pen.areas) < sum(previous), (name, weight)
                assert all(a*b > 0 for a,b in zip(previous, pen.areas, strict=True)), (name, weight)
            before[name] = pen.areas
    print('Formal contour directions and ink growth checked at five weights.', flush=True)


def check_prose(family):
    vf,h=read(family,None)
    ops=all_operators(vf,output_path(family).read_bytes())
    if family == 'Formal':
        check_formal(vf, ops)
    advances=[h.get_glyph_h_advance(i) for i in range(len(vf.getGlyphOrder()))]
    assert len(set(WIDTH[c] for c in digits))>=8
    assert width(h,'iiii')<width(h,'oooo')<width(h,'WWWW')
    assert width(h,'1111')<width(h,'8888')
    for weight in (100,250,400,550,700):
        h.set_variations({'wght':weight})
        assert all(h.get_glyph_h_advance(i)==adv for i,adv in enumerate(advances))
        check_layout(vf,h,False,ops)
        if weight not in WEIGHTS:continue
        sf,sh=read(family,weight)
        check_layout(sf,sh,False,ops)
        m=sf.getBestCmap()
        assert m==vf.getBestCmap()
        if family == 'Formal':
            g=sf['glyf']
            assert sf['OS/2'].sxHeight==g[m[ord('x')]].yMax
            assert sf['OS/2'].sCapHeight==g[m[ord('H')]].yMax==g[m[ord('1')]].yMax
            # All 588 syllables beginning with ㅇ share the same drawing.
            shared = set.intersection(*({c.glyphName for c in g[m[cp]].components}
                                        for cp in range(ord('아'),ord('자'))))
            assert len(shared) == 1
        assert all(sf['hmtx'][m[cp]][0]==HANGUL for cp in KOREAN)
        assert all(shaped(sh,s)==shaped(h,s) for s in SAMPLES)
        fixed=instantiateVariableFont(load(output_path(family)),{'wght':weight},inplace=True,
                         optimize=False,overlap=OverlapMode.KEEP_AND_DONT_SET_FLAGS)
        assert fixed['hmtx'].metrics==sf['hmtx'].metrics
        for name in sf.getGlyphOrder():
            assert fixed['glyf']._getCoordinatesAndControls(name,fixed['hmtx'].metrics)==sf['glyf']._getCoordinatesAndControls(name,sf['hmtx'].metrics),name
    print(family,'static and variable drawings and advances agree at all three weights.',flush=True)


def check_licenses():
    source=load(BASE)
    license_data=(ROOT/'sources/OFL.txt').read_bytes()
    assert (ROOT/'LICENSE').read_bytes()==license_data
    assert b'NAVER Corporation' in license_data
    assert b'SIL OPEN FONT LICENSE Version 1.1' in license_data
    for name in ('D2Coding','D2Coding-Bold'):
        assert f'Reserved Font Name {name}.'.encode() in license_data
    for kind in ('Static','Variable'):
        assert (OUT/kind/'OFL.txt').read_bytes()==license_data
        for path in (OUT/kind).glob('*.ttf'):
            f=load(path)
            for field in (0,7,13,14):
                assert f['name'].getDebugName(field)==source['name'].getDebugName(field),(path,field)
            assert f.getBestCmap()==source.getBestCmap()
            for tag in ('GSUB','GPOS','GDEF'):
                assert f.reader[tag]==source.reader[tag],(path,tag)
    print('NAVER notices and OFL metadata verified in all release fonts.',flush=True)


def check_raster(family):
    for size in [*range(10,25),26,28,30,32,36,48]:
        faces=[]
        for weight in WEIGHTS:
            for variable in (False,True):
                path=output_path(family,None if variable else weight)
                face=ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.BASIC)
                if variable:face.set_variation_by_name(WEIGHTS[weight])
                faces.append(face)
        for text in [*SAMPLES,punctuation]:
            assert len({face.getlength(text) for face in faces})==1,(family,size,text)


def check_release():
    verify_approved()
    check_licenses()
    license_data=(ROOT/'sources/OFL.txt').read_bytes()
    for kind in ('Static','Variable','Code'):
        files=[output_path('Code',w) for w in CODE_WEIGHTS] if kind=='Code' else sorted((OUT/kind).glob('*.ttf'))
        folder=f'Jakeho {VERSION} {kind}/'
        with ZipFile(OUTPUT/f'Jakeho-{VERSION}-{kind}.zip') as z:
            assert z.testzip() is None
            assert sorted(z.namelist())==sorted(folder+n for n in [*(p.name for p in files),'README.txt','OFL.txt'])
            assert z.read(folder+'OFL.txt')==license_data
            assert VERSION.encode() in z.read(folder+'README.txt')
            for p in files:assert z.read(folder+p.name)==p.read_bytes()
    check_code_pair()
    for family in STYLES:
        check_prose(family)
        check_raster(family)


if __name__=='__main__':
    check_release()
