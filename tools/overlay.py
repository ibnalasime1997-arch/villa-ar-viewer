import json,sys
from PIL import Image, ImageDraw
W=json.load(open('/tmp/pdf/walls.json'))
s=17.21
# page -> (west x, north y) of plot corner
orig={'2':(210.7,410.5),'3':(float(sys.argv[1]),float(sys.argv[2])),'4':(float(sys.argv[3]),float(sys.argv[4]))}
K=25
im=Image.new('RGB',(int(22*K)+40,int(33*K)+40),'white'); g=ImageDraw.Draw(im,'RGBA')
def m(pg,x,y):
    ox,oy=orig[pg]; X=(y-oy)/s; Z=(x-ox)/s  # Z from street
    return (20+X*K, 20+(32.56-Z)*K)
for i in range(0,33): g.line([m('2',210.7+i*s,410.5),m('2',210.7+i*s,410.5+22*s)],fill=(230,230,230))
g.polygon([m('2',210.7,410.5),m('2',771.1,410.5),m('2',771.1,789.2),m('2',210.7,789.2)],outline=(0,0,0))
cols={'2':(80,80,80,200),'3':(220,0,0,110),'4':(0,0,220,110)}
for pg in sys.argv[5].split(','):
    for P in W[pg]['walls']:
        if len(P)>=3: g.polygon([m(pg,*p) for p in P],fill=cols[pg])
im.save(sys.argv[6])
