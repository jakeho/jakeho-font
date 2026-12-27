"""Construct the weight masters in memory before applying the text and code grids."""
from fontTools.ttLib.tables.TupleVariation import TupleVariation

from . import fitting
from .axes import describe
from .fonts import SUPPORTS, static_master, variable_master
from .lettering import WEIGHTS
from .spacing import decode, encode


def fit_variable(vf, masters, targets):
    # Fit each master separately. Some crowded Hangul syllables need small
    # per-weight shifts to stay inside the new cell, even at a fixed width.
    regular = masters[400]
    order = vf.getGlyphOrder()
    assert all(m.getGlyphOrder() == order for m in masters.values())
    variations = vf['gvar'].variations
    for name in targets:
        # FontTools returns control points for simple glyphs, component
        # positions for composites, and four metric points for both.
        points = {w: m['glyf']._getCoordinatesAndControls(name, m['hmtx'].metrics)
                  for w, m in masters.items()}
        origin, controls = points[400]
        tuples = []
        for w, support in zip((100, 700), SUPPORTS):
            xy, topology = points[w]
            assert topology == controls, (name, w)
            assert xy[-4:] == origin[-4:], (name, w, 'metrics changed')
            if xy != origin:
                tuples.append(TupleVariation(support, list(xy - origin)))
        variations[name] = tuples
    for tag in ('glyf', 'hmtx', 'OS/2'):
        vf[tag] = regular[tag]


def prepare(style):
    # Round-trip through TrueType to quantize component positions and
    # bearings once. The text and code grids start from the same drawing.
    variable = variable_master(style)
    data = {w: static_master(variable, style, w) for w in WEIGHTS}
    model = fitting.setup(data)
    spans, hangul, parts, _ = model
    masters = {}
    encoded = {}
    for w in WEIGHTS:
        face = masters[w] = fitting.fitted_face(data[w], w, model)
        describe(face, style, w, False)
        face['OS/2'].xAvgCharWidth = fitting.CELL
        encoded[w] = encode(face)
    vf = decode(variable)
    fit_variable(vf, masters, set(spans) | hangul | parts)
    describe(vf, style, 400, True)
    vf['OS/2'].xAvgCharWidth = fitting.CELL
    return encoded, encode(vf)
