"""Match the pen outlines in Thin, Regular and Bold without refitting curves."""
from copy import copy
from math import gcd

from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates


def contours(glyph):
    """Return closed contours as on-curve points with their outgoing controls."""
    start = 0
    for end in glyph.endPtsOfContours:
        indices = [i for i in range(start, end + 1) if glyph.flags[i] & 1]
        assert indices[0] == start
        yield [(glyph.coordinates[i], glyph.coordinates[i+1:j])
               for i, j in zip(indices, indices[1:] + [end + 1])]
        start = end + 1


def relative(path):
    xs, ys = zip(*(p for p, _ in path))
    x0, y0 = min(xs), min(ys)
    w, h = max(1, max(xs)-x0), max(1, max(ys)-y0)
    return [complex((x-x0)/w, (y-y0)/h) for (x, y), _ in path]


def match(reference, paths):
    """Skia can emit bars or counters in a different order at each weight."""
    def bounds(path):
        xs, ys = zip(*(p for p, _ in path))
        area = sum(xs[i-1]*ys[i] - ys[i-1]*xs[i] for i in range(len(xs)))
        return min(xs), min(ys), max(xs), max(ys), (area > 0)*1000

    candidates = [(bounds(path), path) for path in paths]
    out = []
    for shape in reference:
        box = bounds(shape)
        index = min(range(len(candidates)), key=lambda i: sum(
            (x-y)**2 for x, y in zip(box, candidates[i][0])))
        chosen, path = candidates.pop(index)
        assert chosen[-1] == box[-1]
        out.append(path)
    assert not candidates
    return out


def align(paths, new):
    """Find an order-preserving match to Regular, including the closing edge.

    Nib expansion can shift the start of a contour or change its number of
    segments. A missing segment collapses at the corresponding vertex of the
    other drawing. This retains the original curves at each named weight.
    """
    a, b = relative(paths[0]), relative(new)
    k = min(range(len(b)), key=lambda j: abs(a[0]-b[j]))
    new, b = new[k:] + new[:k], b[k:] + b[:k]
    m, n = len(a), len(b)
    a.append(a[0])
    b.append(b[0])
    costs = {(0, 0): 0}
    previous = {}
    for i in range(m+1):
        for j in range(n+1):
            if not (i or j):
                continue
            # Match corners and stroke directions as well as positions.
            def score(step):
                x, y = step
                diff = (a[i]-a[x]) - (b[j]-b[y])
                return costs[step] + abs(diff)**2
            choices = []
            if i and j:
                choices.append((i-1, j-1))
            if i:
                choices.append((i-1, j))
            if j:
                choices.append((i, j-1))
            step = previous[i, j] = min(choices, key=score)
            costs[i, j] = score(step) + abs(a[i]-b[j])**2
    paths = [*paths, new]
    out = [[] for _ in paths]
    i, j = m, n
    while i or j:
        x, y = previous[i, j]
        for path, dest in zip(paths, out):
            start, stop = (y, j) if path is new else (x, i)
            point, controls = path[start % len(path)]
            dest.append((point, controls if start != stop else []))
        i, j = x, y
    return [row[::-1] for row in out]


def compatible(glyphs):
    """Share a TrueType point layout, including straight and quadratic segments."""
    result = [copy(g) for g in glyphs]
    for g in result:
        g.coordinates = GlyphCoordinates()
        g.flags = bytearray()
        g.endPtsOfContours = []
    light, normal, heavy = [list(contours(g)) for g in glyphs]
    for thin, regular, bold in zip(match(normal, light), normal, match(normal, heavy)):
        # Start at an extremum with a close counterpart in both other
        # drawings. A nearest point on just one side may be across a stem.
        points, low, high = map(relative, (regular, thin, bold))
        def anchor(i):
            p = points[i]
            distance = sum(min(abs(p-q) for q in other) for other in (low, high))
            return distance - .4*abs(p-complex(.5, .5))
        k = min(range(len(points)), key=anchor)
        paths = align([regular[k:] + regular[:k]], thin)
        r, t, b = align(paths, bold)
        paths = t, r, b
        for i, segments in enumerate(zip(*paths, strict=True)):
            count = max(len(c) for p, c in segments)
            for g, path, (p, controls) in zip(result, paths, segments):
                if not controls and count:
                    # Promote a line to a quadratic using a collinear
                    # integer control point. Keep the exact line and bounds.
                    q = path[(i+1) % len(path)][0]
                    dx, dy = q[0]-p[0], q[1]-p[1]
                    div = gcd(dx, dy) or 1
                    controls = [(p[0]+dx//div*(div//2), p[1]+dy//div*(div//2))]
                assert len(controls) == count
                g.coordinates.append(p)
                g.coordinates.extend(controls)
                g.flags.extend([1] + [0]*count)
        for g in result:
            g.endPtsOfContours.append(len(g.coordinates)-1)
    return result
