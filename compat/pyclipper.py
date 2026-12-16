"""Stands in for the pyclipper package on Python versions it does not support yet.

The scan reader only uses it to grow text boxes outward, which Shapely can do too.
"""
from shapely.geometry import Polygon

JT_ROUND, ET_CLOSEDPOLYGON = 1, 0


class PyclipperOffset:
    def __init__(self, *args, **kwargs):
        self.paths = []

    def AddPath(self, path, join_type, end_type):
        self.paths.append([tuple(map(float, p)) for p in path])

    def Execute(self, distance):
        out = []
        for path in self.paths:
            grown = Polygon(path).buffer(distance, join_style=1)
            for g in getattr(grown, "geoms", [grown]):
                if not g.is_empty:
                    out.append([[round(x), round(y)] for x, y in g.exterior.coords[:-1]])
        return out
