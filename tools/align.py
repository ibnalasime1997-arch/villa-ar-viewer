import json,sys,numpy as np
from PIL import Image, ImageDraw
W=json.load(open('/tmp/pdf/walls.json'))
def ras(pg, ox, oy, K=8):
    im=Image.new('L',(60*K,60*K),0); g=ImageDraw.Draw(im)
    for P in W[pg]['walls']:
        if len(P)>=3: g.polygon([((x-ox)*K/17.21*1+10*K,(y-oy)*K/17.21+10*K) for x,y in P],fill=1)
    return np.array(im,dtype=np.float32)
A=ras('2',210.7,410.5)
for pg in sys.argv[1:]:
    B=ras(pg,0,0)
    # cross-correlate via FFT
    F=np.fft.irfft2(np.fft.rfft2(A)*np.conj(np.fft.rfft2(B)),s=A.shape)
    idx=np.unravel_index(np.argsort(F.ravel())[-5:],F.shape)
    for iy,ix in zip(*idx):
        sy=iy if iy<A.shape[0]/2 else iy-A.shape[0]; sx=ix if ix<A.shape[1]/2 else ix-A.shape[1]
        # B shifted by (sx,sy) px matches A; page origin = shift in pt
        print(pg, F[iy,ix], 'ox=',round(-sx*17.21/8+ 0,1), 'oy=', round(-sy*17.21/8,1))
