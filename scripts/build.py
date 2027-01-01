"""Build and package Jakeho Daily, Formal and Code directly from the sources."""
from hashlib import sha256
from string import ascii_lowercase, ascii_uppercase, digits
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

from . import masters, upright
from .axes import VERSION
from .fitting import CELL as DRAWING_CELL, HANGUL
from .formal_weights import install_hangul
from .spacing import decode
from .fonts import all_operators
from .lettering import ROOT, STYLES, WEIGHTS, KOREAN, shaped

OUTPUT = ROOT / 'output'
OUT = OUTPUT / f'Jakeho {VERSION}'
CELL = 500
CODE_WEIGHTS = (400, 700)
# Optical advances in thousandths of an em. Keep positions stable as weight changes.
WIDTH = {
    **dict(zip(ascii_uppercase, [
        620,577,604,607,528,522,629,622,398,484,579,515,741,
        628,644,552,650,582,544,569,615,597,766,587,581,558])),
    **dict(zip(ascii_lowercase, [
        530,542,488,545,512,409,532,537,324,353,511,333,735,
        532,539,538,542,419,462,407,531,506,679,495,514,476])),
    **dict(zip(digits,[536,335,533,515,566,524,534,503,538,536])),
    ' ':333, '\u00a0':333, '.':276, ',':293, ':':280, ';':302,
    '!':300, '?':453, "'":244, '"':398, '`':318, '(':353, ')':353,
    '[':394, ']':394, '{':386, '}':386, '|':278, '-':474, '/':463, '\\':463,
    '@':657, '%':608, '&':596,
}


def load(path):
    return TTFont(path, recalcTimestamp=False)


def label(f, family, weight=400, code=False):
    style=WEIGHTS[weight]
    full='Jakeho '+family
    ps='Jakeho'+family+'-'+style
    names={1:full, 2:style, 3:VERSION+';NONE;'+ps,
           4:full if weight==400 else full+' '+style, 5:'Version '+VERSION,
           6:ps, 8:'Jakeho', 16:full, 17:style,
           10:full+(' with fixed-width Latin, double-width Hangul and coding ligatures.'
                    if code else ' with proportional Latin letters and numerals, and handwritten Hangul.')}
    for rec in f['name'].names:
        if rec.nameID in names:
            rec.string=names[rec.nameID].encode(rec.getEncoding())
    f['head'].fontRevision=float(VERSION)
    f['post'].isFixedPitch=int(code)
    os=f['OS/2']
    os.panose.bProportion=9 if code else 3
    os.xAvgCharWidth=CELL if code else round(sum(WIDTH[c] for c in ascii_lowercase+' ')/27)


def char_names(f, data):
    m=f.getBestCmap()
    chars={m[ord(c)]:c for c in WIDTH}
    h=hb.Font(hb.Face(data))
    zero=f.getGlyphName(shaped(h,'0',{'cv01':True})[0][0])
    chars[zero]='0'
    blank=f.getGlyphName(shaped(h,'==')[0][0])
    ops=all_operators(f,data)
    assert len(ops)==112
    # 'www' has a separate contextual form in the source.
    web=shaped(h,'www.')
    if f.getGlyphName(web[0][0])==blank:
        ops[f.getGlyphName(web[2][0])]='www'
    for sub in f['GSUB'].table.LookupList.Lookup[80].SubTable:
        for base,alt in sub.mapping.items():
            if base in chars and alt not in ops:
                chars[alt]=chars[base]
    return chars,ops,blank


def refresh(f, name, advance):
    glyph=f['glyf'][name]
    if glyph.numberOfContours:
        glyph.recalcBounds(f['glyf'])
    f['hmtx'][name]=(advance, getattr(glyph,'xMin',0))


def fit_text(masters, data):
    reg=masters[400]
    chars,ops,blank=char_names(reg,data)
    changed=set(chars)|set(ops)|{blank}
    # The D2 substitution leaves a blank glyph for each preceding character.
    # Give these a small advance and allocate the balance to the last glyph.
    pad=260
    for n in sorted(changed):
        faces=[m['glyf'][n] for m in masters.values()]
        reg_g=faces[1]
        if n==blank:
            for f in masters.values(): refresh(f,n,pad)
            continue
        op=ops.get(n)
        if op:
            count=len(op)
            dst=sum(WIDTH.get(c,DRAWING_CELL) for c in op)
            origin=-(count-1)*pad
            advance=dst+origin
            assert advance>0
        else:
            count=1
            dst=advance=WIDTH[chars[n]]
            origin=0
        if reg_g.numberOfContours<=0:
            for m in masters.values(): refresh(m,n,advance)
            continue
        mid=(reg_g.xMax+reg_g.xMin)/2
        extent=reg_g.xMax-reg_g.xMin
        # Use the three masters to estimate stroke direction. Resize the
        # centre line more than the pen itself, especially on i, l and W.
        xs=[np.array([x for x,y in g.coordinates],float) for g in faces]
        normal=(xs[2]-xs[0]).clip(-44,44)
        if op:
            factor=dst/(count*DRAWING_CELL)
        else:
            c=chars[n]
            if c.isalnum():
                gap=100 if c in '1Iilj' else 89 if c in 'bdfhkmnprtu' else 80
                factor=(dst-gap)/extent
                factor=max(.69,min(1.38,factor))
            else:
                factor=min(1.13,max(.80,(dst-93)/extent))
        mid_new=origin+dst/2
        def transform(k):
            return [(x-mid)*k + d*(1-k)*normal + mid_new
                    for x,d in zip(xs,(.83,1.32,1.83))]
        # The same optical centre and scale are used at all three weights.
        for _ in range(65):
            moved=transform(factor)
            if min(min(x.min()-origin,advance-x.max()) for x in moved)>=15:break
            factor*=.986
        else: raise ValueError((n,advance))
        for f,g,x in zip(masters.values(),faces,moved):
            g.coordinates=GlyphCoordinates([(round(a),y) for a,(_,y) in zip(x,g.coordinates)])
            refresh(f,n,advance)
    # Some contextual arithmetic forms reference the adjusted punctuation.
    for n in changed:
        if reg['glyf'][n].isComposite():
            for f in masters.values(): refresh(f,n,f['hmtx'][n][0])
    return changed


def fit_code(f,weight):
    glyf=f['glyf']
    before=f['hmtx'].metrics.copy()
    syllables={f.getBestCmap()[cp] for cp in KOREAN}
    parts={c.glyphName for n in syllables for c in glyf[n].components}
    composites=[]
    grid={0:0,DRAWING_CELL:CELL,574:CELL,HANGUL:2*CELL,1148:2*CELL}
    for n,(width,_) in before.items():
        a=grid[width]
        glyph=glyf[n]
        if n in parts or not glyph.numberOfContours:
            # These components never stand alone. Keep the Daily drawing.
            f['hmtx'][n]=(a,before[n][1])
            continue
        if glyph.isComposite():
            composites.append(n)
            if n in syllables:
                for c in glyph.components:c.x+=(a-width)//2
            elif width:
                for c in glyph.components:c.x=round(c.x*a/width)
            continue
        if width:
            if width==DRAWING_CELL and glyph.xMin>=0 and glyph.xMax<=DRAWING_CELL:
                # Allow narrow symbols to keep their stroke and silhouette.
                centre=(glyph.xMax+glyph.xMin)/2
                scale=min(1,(a-44)/(glyph.xMax-glyph.xMin or 1))
                translate=(a/2-centre*scale)
            else:
                # Operators have negative bearings covering preceding cells.
                scale,translate=a/width,0
            glyph.coordinates=GlyphCoordinates([(round(x*scale+translate),y) for x,y in glyph.coordinates])
        refresh(f,n,a)
    for n in composites:refresh(f,n,grid[before[n][0]])
    label(f,'Code',weight,code=True)


def output_path(family,weight=None):
    folder='Variable' if weight is None else 'Static'
    suffix='' if weight is None else '-'+WEIGHTS[weight]
    return OUT/folder/f'Jakeho{family}{suffix}.ttf'


def build_text(family, data, variable):
    faces = {w: decode(data[w]) for w in WEIGHTS}
    targets = fit_text(faces, data[400])
    vf = decode(variable)
    if family == 'Formal':
        chars, ops, _ = char_names(faces[400], data[400])
        upright_targets, unused = upright.redraw(faces, chars, ops)
        targets.update(upright_targets)
        for font in [*faces.values(), vf]:
            upright.remove_spare_parts(font, unused)
    for w, face in faces.items():
        label(face, family, w)
    masters.fit_variable(vf, faces, targets)
    label(vf, family)
    if family == 'Formal':
        install_hangul(faces, vf)
    for w, face in faces.items():
        face.save(output_path(family,w))
    vf.save(output_path(family))
    print('Jakeho', family, 'static and variable fonts built',flush=True)


def build():
    for kind in ('Static', 'Variable'):
        (OUT/kind).mkdir(exist_ok=True, parents=True)
    for family in STYLES:
        data, variable = masters.prepare(family)
        if family == 'Daily':
            for weight in CODE_WEIGHTS:
                code = decode(data[weight])
                fit_code(code,weight)
                code.save(output_path('Code',weight))
                print('Jakeho Code', WEIGHTS[weight], 'built',flush=True)
        build_text(family, data, variable)


def verify_approved():
    manifest=ROOT/'scripts'/f'approved-{VERSION}.sha256'
    expected={name:digest for digest,name in (line.split('  ',1) for line in manifest.read_text().splitlines())}
    actual={p.relative_to(OUT).as_posix():sha256(p.read_bytes()).hexdigest()
            for kind in ('Static','Variable') for p in (OUT/kind).glob('*.ttf')}
    if len(expected)!=len(STYLES)*(len(WEIGHTS)+1)+len(CODE_WEIGHTS) or actual!=expected:
        changed=sorted(k for k in actual.keys() | expected.keys() if actual.get(k)!=expected.get(k))
        raise ValueError(f'Files differ from the approved {VERSION} fonts: {changed}')


def package():
    verify_approved()
    license_data=(ROOT/'sources/OFL.txt').read_bytes()
    notes={
        'Static':'Jakeho Daily and Jakeho Formal each include Thin, Regular and Bold.\n'
                 'Jakeho Code includes Regular and Bold.\n',
        'Variable':'Jakeho Daily and Jakeho Formal support weights 100 through 700.\n'
                   'Jakeho Code is available separately in static Regular and Bold.\n',
        'Code':'Jakeho Code includes static Regular and Bold based on Daily.\n'
               'ASCII uses 500 units and Hangul uses 1,000. Enable calt and liga for\n'
               'coding ligatures. The optional cv01 feature selects a dotted zero.\n'
    }
    for kind in ('Static','Variable','Code'):
        fonts=([output_path('Code',w) for w in CODE_WEIGHTS] if kind=='Code'
               else sorted((OUT/kind).glob('*.ttf')))
        assert len(fonts)=={'Static':8, 'Variable':2, 'Code':2}[kind]
        info=f'Jakeho {VERSION}  /  {kind}\n\n'+notes[kind]
        if kind!='Code':
            info+='\nDaily and Formal use proportional English letters and numbers.\n'
            info+='Choose one format and keep just one active version of each family.\n'
        if kind=='Static':
            info+='Both Code weights use the D2Coding grid. Enable liga and calt\n'
            info+='for coding ligatures and cv01 for a dotted zero.\n'
        info+='\nOn macOS, choose Replace when Font Book finds an earlier Jakeho copy.\n'
        info+='If the old version still appears, choose File > Resolve Duplicates,\n'
        info+=f'then Resolve Manually and keep Version {VERSION}.\n'
        info+='\nIncludes NAVER D2 Coding Ligature material. Keep the copyright notices\nand SIL Open Font License with these fonts when sharing them.\n'
        items={p.name:p.read_bytes() for p in fonts}
        items.update({'OFL.txt':license_data, 'README.txt':info.encode()})
        if kind!='Code':
            for name in ('OFL.txt','README.txt'):(OUT/kind/name).write_bytes(items[name])
        archive=OUTPUT/f'Jakeho-{VERSION}-{kind}.zip'
        folder=f'Jakeho {VERSION} {kind}/'
        with ZipFile(archive,'w') as z:
            for name,data in items.items():
                entry=ZipInfo(folder+name,(2026,12,28,0,0,0))
                entry.create_system=3
                entry.external_attr=0o100644 << 16
                z.writestr(entry,data,compress_type=ZIP_DEFLATED,compresslevel=8)
        with ZipFile(archive) as z:
            assert z.testzip() is None
            assert all(z.read(folder+name)==data for name,data in items.items())
        print(archive.name,'verified')


if __name__=='__main__':
    build()
    package()
