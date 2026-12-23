"""Deterministic damped response for a sampled scalar driver. Angles must be unwrapped first."""
import math


def finite(x):
    return type(x) in (int,float) and math.isfinite(x)


def smooth(t):
    t=min(1.,max(0.,t))
    return t*t*(3-2*t)


def offsets(samples, fps, *, hz, damping, gain, limit, segments, settle=0):
    """Numerically integrate a damped spring with a linearly moving target.
    Offsets are additive, limited in the same units as the input. Each segment starts at rest.
    Segments are contiguous inclusive zero-based pairs sharing an endpoint. Any fade is explicit.
    """
    y=list(samples)
    if (len(y)<3 or not all(finite(x) for x in (*y,fps,hz,damping,gain,limit)) or
        min(fps,hz,limit)<=0 or hz>=fps*.5 or not 0<damping<=2 or
        type(settle) is not int or settle<0 or not segments):
        raise ValueError('invalid driver, frequency, damping, or reset settings')
    start=0
    result=[0.]*len(y)
    omega=math.tau*hz
    steps=max(4,math.ceil(omega*(1+2*damping)/(.48*fps)))
    dt=1./(fps*steps)
    for first,last in segments:
        if type(first) is not int or type(last) is not int or first!=start or not first+max(1,settle)<last<len(y):
            raise ValueError('invalid segment coverage')
        if first and abs(result[first])>1.e-9:
            raise ValueError('cannot reset a moving layer without settling')
        value=y[first];velocity=0.
        for i in range(first+1,last+1):
            for j in range(steps):
                target=y[i-1]+(y[i]-y[i-1])*(j+1)/steps
                accel=omega*omega*(target-value)-2.*damping*omega*velocity
                velocity+=accel*dt
                value+=velocity*dt
            raw=(value-y[i])*gain
            if not finite(raw):raise ValueError('response diverged')
            fade=smooth((last-i)/settle) if settle else 1.
            result[i]=limit*math.tanh(raw/limit)*fade
        start=last
    if start!=len(y)-1:raise ValueError('incomplete segments')
    return result
