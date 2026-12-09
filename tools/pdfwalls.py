import sys, pymupdf as fitz
from PIL import Image, ImageDraw
pdf, page, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
d = fitz.open(pdf); p = d[page]
S = 3
im = Image.new('RGB', (int(p.rect.width*S), int(p.rect.height*S)), 'white'); g = ImageDraw.Draw(im)
def col(c): return tuple(int(v*255) for v in c)
for x in p.get_drawings():
    f = x.get('fill'); c = x.get('color')
    key = tuple(round(v,2) for v in (f or c or (0,0,0)))
    sel = sys.argv[4] if len(sys.argv)>4 else 'gray'
    if sel=='gray' and not (f and key==(0.5,0.5,0.5)): continue
    for it in x['items']:
        if it[0]=='l': g.line([(it[1].x*S,it[1].y*S),(it[2].x*S,it[2].y*S)], fill=(200,0,0), width=1)
        elif it[0]=='re':
            r=it[1]; g.rectangle([r.x0*S,r.y0*S,r.x1*S,r.y1*S], fill=(60,60,60))
        elif it[0]=='qu':
            q=it[1]; g.polygon([(q.ul.x*S,q.ul.y*S),(q.ur.x*S,q.ur.y*S),(q.lr.x*S,q.lr.y*S),(q.ll.x*S,q.ll.y*S)], fill=(60,60,60))
        elif it[0]=='c': pass
im = im.rotate(90, expand=True)
bb = Image.eval(im.convert('L'), lambda v: 255-v).getbbox(); print(bb, im.size)
im.crop(bb).save(out)
