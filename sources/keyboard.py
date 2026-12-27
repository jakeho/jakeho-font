"""Editable Jakeho pen paths for printable ASCII punctuation and coding operators.

Each drawing unit is 10 font units in the 1000-unit em. The
baseline is y=0 and the Latin cell is 57.4 units wide.
Each pair contains both hands, Daily first, from the handwritten samples.
"""
import string
import pathops
from fontTools.svgLib.path import parse_path
from .latin import inked

SAMPLED = {
    '.': ('M27 7 L30 5', 'M27 7 L30 5.5'),
    ',': ('M22 10 Q42 3 26 -12', 'M22 10 Q42 2 25 -10'),
    '!': ('M27 71 Q24 41 27 25 Q28 22 35 28 M30 7 L32 6',
          'M28 71 Q26 35 29 24 M29 7 L31 6'),
    '?': ('M14 70 Q29 69 42 57 Q45 52 37 44 Q26 31 25 22 M30 7 L33 5',
          'M14 69 C31 76 50 60 38 45 Q27 31 27 23 M29 7 L31 6'),
    ';': ('M25 44 L30 39 M25 12 Q41 0 22 -12',
          'M27 44 L29 42 M26 12 Q43 -3 21 -12'),
    ':': ('M25 44 L29 39 M27 9 L31 5',
          'M27 44 L28 41 M28 8 L30 6'),
    "'": ('M32 73 Q31 64 24 54','M30 73 L27 54'),
    '"': ('M23 73 Q18 64 16 54 M40 70 L38 55',
          'M21 73 L17 53 M39 74 L37 55'),
    '(': ('M39 78 C26 65 13 36 21 16 Q24 4 44 -9',
          'M38 78 C24 63 18 40 21 22 Q23 0 43 -9'),
    ')': ('M17 78 Q45 37 19 -9',
          'M17 78 Q32 56 33 38 Q33 22 16 -9'),
    '-': ('M10 33 Q26 29 47 34', 'M10 34 Q27 31 47 33'),
    '/': ('M48 76 Q28 38 12 0 L12 -6', 'M46 76 Q29 30 11 -6'),
}

MARKS={
    # A tilted oval, the inner loop high in Daily and lower in Formal.
    '@':(
        'M37 43 C32 58 18 59 17 38 C16 18 32 16 37 42 '
        'Q38 17 46 24 C58 38 42 72 28 72 C20 70 6 57 6 38 '
        'C6 17 18 -7 42 9',
        'M38 44 Q32 56 25 49 C16 41 14 20 24 23 Q33 24 36 41 '
        'C38 23 44 15 49 29 C58 52 41 70 25 71 C13 71 4 52 6 36 '
        'C8 10 19 -5 42 10'),
    '#':(
        'M24 68 Q16 48 18 6 M42 67 Q38 48 36 4 '
        'M7 46 Q28 45 50 46 M9 25 Q26 22 48 25',
        'M29 66 Q20 47 12 7 M46 69 Q36 43 30 5 '
        'M9 45 Q25 43 51 45 M6 26 Q23 23 47 25'),
    '$':(
        'M45 55 C45 70 31 68 12 54 Q6 48 16 45 L39 39 '
        'C56 34 40 18 17 19 L11 21 M25 78 Q27 39 33 -5',
        'M46 55 C40 71 28 71 14 56 Q6 45 17 43 '
        'C38 49 52 37 46 25 Q32 6 10 25 M30 81 Q31 30 27 -6'),
    # The handwritten percent uses two filled pen dabs, not hollow rings.
    '%':(
        'M46 70 Q25 41 14 3 M11 54 L14 57 M45 23 L46 20',
        'M48 70 Q23 39 13 4 M10 56 L14 57 M44 19 L46 22'),
    '&':(
        'M50 7 C30 17 11 40 11 57 Q12 67 33 70 '
        'C55 72 34 43 22 30 Q8 16 10 7 Q25 8 46 25',
        'M49 8 C27 25 11 49 17 59 Q24 66 36 68 '
        'Q49 67 39 50 C27 37 9 30 7 8 Q24 8 49 34'),
    '^':(
        'M10 45 Q20 54 29 71 Q37 54 42 49 L46 50',
        'M8 45 L25 70 Q37 56 49 48'),
    # The asterisks have three crossing strokes. The long diagonal in
    # Daily travels past the intersection and curves down towards the left.
    '*':(
        'M47 65 Q25 40 20 10 M13 58 Q24 39 44 30 M7 40 Q25 38 43 39',
        'M45 58 Q28 38 21 16 M18 55 Q28 35 44 20 M8 38 Q25 35 49 38'),
    '_':(
        'M10 -10 Q21 -10 46 -8',
        'M8 -10 Q29 -9 46 -8 L49 -10'),
    '+':(
        'M29 55 Q26 20 31 13 M7 32 Q31 33 49 35',
        'M27 58 Q27 18 31 10 L33 11 M6 33 L50 35'),
    '=':(
        'M9 45 Q33 45 48 42 M8 21 C21 18 34 25 49 19',
        'M9 44 Q25 43 50 45 M7 21 Q24 23 48 22'),
    '<':(
        'M44 62 Q31 44 13 34 Q23 20 45 8',
        'M44 62 Q30 45 12 34 Q25 15 46 9'),
    '>':(
        'M12 61 Q22 46 44 42 Q30 30 16 6',
        'M12 61 Q20 51 45 42 Q32 26 18 5'),
    '[':(
        'M42 77 L17 76 Q17 58 14 -8 Q28 -8 44 -5',
        'M43 75 L15 77 Q11 15 15 -8 Q32 -5 46 -4'),
    ']':(
        'M16 74 L43 78 Q34 41 42 -9 Q30 -5 17 -5',
        'M15 75 L43 78 Q37 44 42 -7 L14 -9'),
    '\\':(
        'M8 75 C20 51 27 19 49 -4',
        'M10 76 Q26 24 47 -4'),
    # Use the longer first left brace and the second right brace for Daily.
    # Open the small cusps enough for the heavier weight at editor sizes.
    '{':(
        'M40 75 Q28 87 27 70 C27 60 42 40 15 39 '
        'C34 34 22 8 34 -9',
        'M42 73 Q35 84 28 74 C22 65 38 38 14 39 '
        'C32 38 19 2 33 -10'),
    '}':(
        'M16 77 Q31 77 27 65 Q21 43 40 42 '
        'C21 40 34 -2 23 -8',
        'M17 77 Q31 80 27 66 C22 53 23 45 41 43 '
        'C25 40 40 -5 19 -9'),
    '|':(
        'M27 78 Q26 54 29 42 M30 26 L30 -9',
        'M26 78 Q25 51 29 41 M30 26 L33 -9'),
    '\x60':(
        'M21 73 Q27 63 37 55',
        'M19 73 Q29 62 39 57'),
    '~':(
        'M7 26 Q14 46 26 36 Q38 23 50 40',
        'M7 29 C8 34 20 47 31 35 Q42 23 51 40'),
}

PEN = {**SAMPLED, **MARKS}
assert set(PEN)==set(string.punctuation) and len(PEN)==32
CELL=574


def width(ch,formal):
    # Dots and small, isolated strokes carry more ink. Leave extra room
    # inside the small counters of @ and % at the heaviest weight.
    if ch=='.':return 99
    if ch in "',\"\x60:;":return 83 if formal else 81
    if ch in '@%':return 58
    if ch in '#$&*':return 64
    return 72 if formal else 70


def symbol(ch,formal):
    path=pathops.Path()
    line=PEN[ch][int(formal)]
    if ch=='%':
        # Give the short dabs enough ink to survive rasterizing at 14 px.
        from fontTools.pens.ttGlyphPen import TTGlyphPen
        pen=TTGlyphPen(None)
        for i,stroke in enumerate(line.split('M')[1:]):
            part=pathops.Path()
            parse_path('M'+stroke,part.getPen())
            inked(part.transform(scaleX=10,scaleY=10),65 if i==0 else 103).draw(pen,None)
        q=pen.glyph()
        q.recalcBounds(None)
        return q
    parse_path(line,path.getPen())
    return inked(path.transform(scaleX=10,scaleY=10),width(ch,formal))


def joined(op,formal):
    """Give long operators the pen movement of their individual marks."""
    length=len(op)*CELL/10
    l,r=10,length-10
    mid=length/2
    path=pathops.Path()
    pen=path.getPen()

    def bar(left,right,y,lower=False):
        w=right-left
        pen.moveTo((left,y))
        if formal:
            pen.qCurveTo((left+w*.49,y+(-.9 if not lower else 1.6)),(right,y+.8))
        elif lower:
            pen.curveTo((left+w*.31,y-1.9),(left+w*.68,y+3.3),(right,y-1.9))
        else:
            pen.qCurveTo((left+w*.58,y+.7),(right,y-1.6))
        pen.endPath()

    def angle(top,tip,bottom):
        x,y=top
        dx,dy=tip[0]-x,tip[1]-y
        ex,ey=bottom[0]-tip[0],bottom[1]-tip[1]
        pen.moveTo(top)
        pen.qCurveTo((x+dx*.43,y+dy*(.69 if dx>0 else .58)),tip)
        pen.qCurveTo((tip[0]+ex*(.55 if formal else .62),tip[1]+ey*.38),bottom)
        pen.endPath()

    def wave(left,right,y):
        w=right-left
        pen.moveTo((left,y-5))
        if formal:
            pen.curveTo((left+.2*w,y+13),(left+.32*w,y+10),(left+.55*w,y+1))
            pen.qCurveTo((left+.8*w,y-10),(right,y+6))
        else:
            pen.qCurveTo((left+.19*w,y+11),(left+.46*w,y+3))
            pen.qCurveTo((left+.72*w,y-9),(right,y+6))
        pen.endPath()

    if op in ('==','===','!=','!==','/=','/==','=/='):
        triple=op in ('===','!==','/==')
        for k,y in enumerate((55,33,11) if triple else (44,22)):
            bar(l,r,y,k>0)
        if op not in ('==','==='):
            pen.moveTo((mid-18,0))
            pen.qCurveTo((mid-2,35),(mid+18,67))
            pen.endPath()
    elif op in ('<=','>='):
        direction=1 if op[0]=='>' else -1
        start=mid-direction*25
        angle((start,69),(mid+direction*25,51 if direction==1 else 45),
              (start+(5 if direction==1 else 0),24))
        bar(mid-27,mid+27,6,True)
    elif op in ('->','<-','-->','<--','<->','=>','==>','<==','<=>','~>','~~>','<~','<~~','<~>'):
        back=op.startswith('<')
        forth=op.endswith('>')
        if back:angle((l+29,62),(l,33),(l+30,5))
        if forth:angle((r-31,61),(r,35),(r-27,5))
        if '~' in op:
            n=op.count('~')
            if n==1:wave(l,r,33)
            else:
                pen.moveTo((l,30))
                for i in range(n):
                    x=l+(r-l)*i/n
                    w=(r-l)/n
                    pen.curveTo((x+w*.32,56),(x+w*.64,13),(x+w,30 if i<n-1 else 35))
                pen.endPath()
        elif '=' in op:
            for k,y in enumerate((42,24)):bar(l+9*back,r-10*forth,y,k==1)
        else:
            bar(l,r,33)
    elif op=='~=':
        wave(mid-31,mid+31,45)
        bar(mid-30,mid+30,18,True)
    elif op in ('--','---'):
        pen.moveTo((l,32))
        if formal:
            pen.lineTo((r,32.6))
        else:
            pen.qCurveTo((mid,30),(r,33.7))
        pen.endPath()
    elif op=='__':
        pen.moveTo((l,-10))
        pen.qCurveTo((mid,-10),(r,-8))
        if formal:pen.lineTo((r+1,-10))
        pen.endPath()
    else:
        return None
    return inked(path.transform(scaleX=10,scaleY=10),72 if formal else 70)


def ligature(op,formal):
    """Draw the mark backwards from the last cell, as required by D2's GSUB."""
    cells=len(op)
    g=joined(op,formal)
    if g is None:
        # Closer optical spacing for pairs with little horizontal ink.
        from fontTools.pens.ttGlyphPen import TTGlyphPen
        from fontTools.pens.transformPen import TransformPen
        pen=TTGlyphPen(None)
        pieces=[symbol(ch,formal) for ch in op]
        gaps={'!!':155,'||':215,'::':210,':::':214,'...':245,'..':230,';;':180,
              '&&':63,'??':74,'//':42,'///':34,'\\\\':42,'\\\\\\':38,
              '++':56,'+++':52,'**':55,'***':47,'<>':72,'<<':36,'>>':36}
        gap=gaps.get(op,64)
        widths=[s.xMax-s.xMin for s in pieces]
        full=sum(widths)+gap*(cells-1)
        scale=min(1.,(cells*CELL-96)/full)
        x=(cells*CELL-full*scale)/2
        for i,(ch,part,w) in enumerate(zip(op,pieces,widths)):
            part.draw(TransformPen(pen,(scale,0,0,1,round(x-part.xMin*scale),0)),None)
            x+=(w+gap)*scale
        g=pen.glyph()
    g.coordinates.translate((-(cells-1)*CELL,0))
    g.recalcBounds(None)
    return g
