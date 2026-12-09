import sys, pymupdf as fitz
from PIL import Image, ImageDraw
pdf, page, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
mode = sys.argv[4]  # 'fills' or stroke color key like 0.5,0.5,0.5
d = fitz.open(pdf); p = d[page]; S = 3
im = Image.new('RGB', (int(p.rect.width*S), int(p.rect.height*S)), 'white'); g = ImageDraw.Draw(im)
def pts(x):
    ps=[]
    for it in x['items']:
        if it[0]=='l': ps += [it[1], it[2]]
        elif it[0]=='c': ps += [it[1], it[4]]
        elif it[0]=='re': r=it[1]; ps += [r.tl, r.tr, r.br, r.bl]
        elif it[0]=='qu': q=it[1]; ps += [q.ul,q.ur,q.lr,q.ll]
    return [(a.x*S,a.y*S) for a in ps]
for x in p.get_drawings():
    f=x.get('fill'); c=x.get('color')
    if mode=='fills':
        if not f: continue
        k=tuple(round(v,2) for v in f)
        if k in [(0.74,0.83,0.65),(1.0,1.0,1.0)]: continue
        P=pts(x)
        if len(P)>=3: g.polygon(P, fill=tuple(int(v*255) for v in f))
    else:
        if not c or f: continue
        k=','.join(str(round(v,2)) for v in c)
        if k!=mode: continue
        for it in x['items']:
            if it[0]=='l': g.line([(it[1].x*S,it[1].y*S),(it[2].x*S,it[2].y*S)], fill=(0,0,0), width=2)
            elif it[0]=='re': r=it[1]; g.rectangle([r.x0*S,r.y0*S,r.x1*S,r.y1*S], outline=(0,0,0), width=2)
im = im.rotate(90, expand=True)
bb = Image.eval(im.convert('L'), lambda v: 255-v).getbbox(); print(bb)
im.crop(bb).save(out)
