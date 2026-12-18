"""A public teaching experiment in local identifiability of a blind diffraction camera."""
from .camera import CORNERS, PATTERNS, alternative, contrast, frame, rank, specimen

__all__ = ["DiffractionLab", "diagnose"]
BUDGET = 6
FIRST = (0,1,2,6,7,8)
SECOND = (0,1,2,4,6,8)


def _id(n):
    return type(n) is int and 0 <= n < 9


def _plan(obj):
    if type(obj) is not dict or obj.keys()!={"offsets"}:
        raise ValueError('Use {"offsets":[0,1,2,6,7,8]} with your own positions.')
    points = obj["offsets"]
    if (type(points) is not list or not 1<=len(points)<=BUDGET or
        not all(_id(i) for i in points) or len(set(points))!=len(points)):
        raise ValueError("Choose one to six distinct integer offsets between 0 and 8.")
    return sorted(points)


def _aliases(points):
    return [name for name,(a,b) in PATTERNS.items()
            if len({(a*(i//3)+b*(i%3))%2 for i in points})==1]


def diagnose(offsets):
    """Check a proposal at a public specimen, with an explicit two-camera comparison."""
    points = _plan({"offsets":offsets})
    missing = sorted(set(CORNERS)-set(points))
    aliases = _aliases(points)
    case = missing[0] if missing else (aliases or ["row stripes"])[0]
    base = specimen()
    other = alternative(case,points[0])
    rows = []
    contrasts = {}
    for j in range(9):
        y,J = frame(base,j,j in points)
        rows.extend(J)
        contrasts[j] = contrast(y,frame(other,j)[0])
    numeric = rank(rows)
    best = max(points,key=lambda j:contrasts[j]["max_difference"])
    unseen = max(set(range(9))-set(points),key=lambda j:(contrasts[j]["max_difference"],-j))
    name = f"corner at offset {case}" if missing else case
    result = dict(offsets=points, missing_corners=missing, parity_aliases=aliases,
                  local_rank=numeric, target_rank=101,
                  comparison=name, selected=dict(offset=best,**contrasts[best]),
                  outside=dict(offset=unseen,**contrasts[unseen]))
    if missing:
        result["finding"] = "Some specimen corners never enter the beam."
    elif aliases:
        result["finding"] = "The specimen and illumination changes cancel in every selected view."
    elif numeric==101:
        result["finding"] = "This specimen reaches full local rank modulo five symmetries."
    else:
        result["finding"] = "The numerical camera still has a rank deficit."
    return result


class DiffractionLab:
    """Compatible with LabSession. Accepted readings commit offsets to the proposed geometry."""
    fields = frozenset({"offsets"})

    def __init__(self):
        self._views = []

    def describe(self):
        return {
            "title":"Diffraction | Can two specimens give the same image?",
            "task":"Choose six distinct positions of a 4x4 beam on a 6x6 specimen. "
                   "Reach local rank 101 after allowing for five phase and scale symmetries.",
            "offset_grid":[[0,1,2],[3,4,5],[6,7,8]],
            "start":'Try probe {"op":"compare"} to see what changes when you move one exposure.',
            "probe":'Use probe {"offsets":[0,1,2,6,7,8]} to inspect any 1 to 6 positions for free.',
            "preview":'Try probe {"op":"preview","exposures":[]} to test any hypothetical sequence without spending readings.',
            "acquire":'Optional. Use acquire {"offset":0} to compare a fixed pair with opposite '
                      'row stripes. Each recorded position must be in your final design.',
            "submit":'Use submit {"offsets":[...]} with six positions. '
                     'The check concerns this public camera and local rank only.',
            "budget":BUDGET, "used":len(self._views), "remaining":BUDGET-len(self._views),
            "recorded":self._views[:],
        }

    @staticmethod
    def example():
        return ['lab diffraction','probe {"op":"compare"}',
                'acquire {"offset":1}', 'acquire {"offset":4}',
                'check {"offsets":[0,1,2,4,6,8]}',
                'submit {"offsets":[0,1,2,4,6,8]}','replay']

    def acquire(self,obj):
        if type(obj) is not dict or obj.keys()!={"offset"} or not _id(obj["offset"]):
            raise ValueError('Use acquire {"offset":N} with an integer from 0 to 8.')
        j = obj["offset"]
        if len(self._views)>=BUDGET or j in self._views:
            raise ValueError("Choose an unused position within the six-exposure budget.")
        result = contrast(frame(specimen(),j)[0],frame(alternative("row stripes"),j)[0])
        self._views.append(j)
        return dict(offset=j,remaining=BUDGET-len(self._views),comparison="row stripes",**result)

    def probe(self,obj):
        if type(obj) is dict and set(obj)=={"op","exposures"} and obj["op"]=="preview":
            from .preview import preview
            return preview(obj["exposures"])
        if type(obj) is dict and obj=={"op":"compare"}:
            return dict(before=diagnose(list(FIRST)),after=diagnose(list(SECOND)),
                        change="Move the exposure at 7 to 4. All four corners remain covered.")
        return diagnose(_plan(obj))

    def check(self,obj):
        points = _plan(obj)
        result = diagnose(points)
        skipped = sorted(set(self._views)-set(points))
        ok = (len(points)==BUDGET and not skipped and not result["missing_corners"]
              and not result["parity_aliases"] and result["local_rank"]==101)
        return {"pass":ok,"recorded_offsets_missing":skipped,**result}
