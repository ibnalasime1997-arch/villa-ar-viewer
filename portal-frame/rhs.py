"""Rectangular hollow section (cold formed). Design wall = 0.93 t (AISC B4.2, conservative). mm units."""
import math
class RHS:
    def __init__(s,h,b,t,Fy=275.,k=.93):
        s.h,s.b,s.t,s.Fy=h,b,t,Fy; s.kg=s._p(h,b,t)[0]*7850e-6; s.td=k*t
        s.A,s.Ix,s.Zx=s._p(h,b,s.td); _,s.Iy,s.Zy=s._p(b,h,s.td)
        s.Sx=s.Ix/(h/2); s.Sy=s.Iy/(b/2); s.rx=math.sqrt(s.Ix/s.A); s.ry=math.sqrt(s.Iy/s.A)
        s.lf=(b-3*s.td)/s.td; s.lw=(h-3*s.td)/s.td; r=math.sqrt(2e5/Fy)
        s.lpf,s.lpw=1.12*r,2.42*r; s.ok=s.lf<=s.lpf and s.lw<=s.lpw and (h-3*s.td)/s.td<=1.12*r*9
        s.phx=.9*Fy*s.Zx/1e6; be=min(1,s._be(h)); s.phy=.9*Fy*(s.Zy if s.lw<=s.lpf else s.Sy*be)/1e6   # weak axis: tall walls are the flanges
        s.phV=.9*.6*Fy*2*(h-3*s.td)*s.td/1e3
        # lateral-torsional buckling limit (AISC 360-16 F7.4)
        J=2*s.td*(h-s.td)**2*(b-s.td)**2/(h+b-2*s.td); s.J=J; s.Lp=.13*2e5*s.ry*math.sqrt(J*s.A)/(Fy*s.Zx); s.Lr=2*2e5*s.ry*math.sqrt(J*s.A)/(.7*Fy*s.Sx)
    def _be(s,h):
        c=h-3*s.td; r=math.sqrt(2e5/s.Fy); return (1.92*s.td*r*(1-.38/(c/s.td)*r))/c
    def _p(s,h,b,t):    # exact box with outer corner radius 2t, inner t
        def z(H,B,R):   # area, I, half static moment*2 of rounded rectangle about mid-height
            n=400; A=I=Z=0
            for i in range(n):
                y=(i+.5)*H/2/n; d=y-(H/2-R); w=B-2*(R-math.sqrt(max(R*R-d*d,0))) if d>0 else B
                A+=2*w*H/2/n; I+=2*w*y*y*H/2/n; Z+=2*w*y*H/2/n
            return A,I,Z
        o,i=z(h,b,2*t),z(h-2*t,b-2*t,t); return [x-y for x,y in zip(o,i)]
    def ltb(s,Lb,Cb=1.):
        Mp=s.Fy*s.Zx/1e6; return .9*(Mp if Lb<=s.Lp else min(Mp,Cb*(Mp-(Mp-.7*s.Fy*s.Sx/1e6)*(Lb-s.Lp)/(s.Lr-s.Lp))))
