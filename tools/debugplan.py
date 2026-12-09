import json,sys
from PIL import Image, ImageDraw
J=json.load(open(sys.argv[1])); K=30
ims=[]
for L in J['levels']:
    im=Image.new('RGB',(int(23*K),int(34*K)),'white'); g=ImageDraw.Draw(im,'RGBA')
    T=lambda p:(10+p[0]*K, 10+p[1]*K)
    for f in L['footprint']: g.polygon([T(p) for p in f],fill=(255,240,200))
    for w in L['walls']: g.polygon([T(p) for p in w['outer']],fill=(60,60,60))
    col={'door':(0,170,0),'window':(0,90,255),'opening':(230,0,0)}
    for o in L['openings']: g.line([T(o['a']),T(o['b'])],fill=col[o['kind']],width=6)
    for i in range(0,34,2): g.text((0,10+i*K),str(i),fill=(150,150,150))
    for i in range(0,23,2): g.text((10+i*K,0),str(i),fill=(150,150,150))
    ims.append(im)
W=sum(i.width for i in ims); out=Image.new('RGB',(W,ims[0].height),'white'); x=0
for i in ims: out.paste(i,(x,0)); x+=i.width
out.save(sys.argv[2])
