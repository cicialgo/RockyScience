"""Recompute the rational constants of the analytic impossibility argument in Bound.md."""
import json
from fractions import Fraction as Q


def gap(e):
    if not Q(0)<=e<=Q(".00059"):
        raise ValueError("Use the proven range.")
    lower_mean=1-Q(".18")-e
    upper_mean=1+Q(".18")+e
    # If L=min(u)<=0 then the pressure difference contradiction has this lower bound.
    diffusion_margin=Q(".45")*(6*lower_mean-2*upper_mean)
    # Grouped slope energy. Sum of 12 equally spaced squared sines is exactly 6.
    squared=(Q(0),Q(1,4),Q(3,4),Q(1),Q(3,4),Q(1,4))*2
    if len(squared)!=12 or sum(squared)!=6 or max(squared)>1:
        raise ArithmeticError("Slope identity failed.")
    energy=sum(squared)*Q(".18")**2
    endpoint_loss=2*12*Q(".18")*e
    lower=2*Q(".24")*(energy-endpoint_loss)
    upper=(Q("1.3")+4*Q(".48")*(1+e))*48*e
    if not (diffusion_margin>0 and lower>upper):
        raise ArithmeticError("No contradiction.")
    delta=(lower-upper)*Q(".9")/(24*(Q("1.3")+4*Q(".48")*(1+e)))
    if e==Q(".00015") and delta!=Q(1022679,1257925000):
        raise ArithmeticError("Unexpected curvature bound.")
    return dict(min_max_pure_quadratic=str(delta),tolerance=str(e),diffusion_margin=str(diffusion_margin),
                lower_fraction=str(lower),upper_fraction=str(upper),
                lower=float(lower),upper=float(upper),gap=float(lower-upper))


if __name__=="__main__":
    print(json.dumps([gap(Q(".00015")),gap(Q(".00059"))],indent=2))
