import sys, json, pymupdf as fitz
pdf=sys.argv[1]
d=fitz.open(pdf)
res={}
for pi in (2,3,4):
    p=d[pi]; walls=[]; blue=[]
    for x in p.get_drawings():
        f=x.get('fill'); c=x.get('color')
        if f and tuple(round(v,2) for v in f)==(0.5,0.5,0.5):
            P=[]
            for it in x['items']:
                if it[0]=='l': P+= [(it[1].x,it[1].y),(it[2].x,it[2].y)]
                elif it[0]=='re': r=it[1]; P+=[(r.x0,r.y0),(r.x1,r.y0),(r.x1,r.y1),(r.x0,r.y1)]
                elif it[0]=='qu': q=it[1]; P+=[(q.ul.x,q.ul.y),(q.ur.x,q.ur.y),(q.lr.x,q.lr.y),(q.ll.x,q.ll.y)]
                elif it[0]=='c': P+=[(it[1].x,it[1].y),(it[4].x,it[4].y)]
            walls.append(P)
        if c and not f and tuple(round(v,2) for v in c)==(0.0,0.0,1.0):
            for it in x['items']:
                if it[0]=='l': blue.append([it[1].x,it[1].y,it[2].x,it[2].y])
    res[pi]={'walls':walls,'blue':blue}
    xs=[a for P in walls for a,b in P]; ys=[b for P in walls for a,b in P]
    print(pi, len(walls), len(blue), min(xs),max(xs),min(ys),max(ys))
json.dump(res,open(sys.argv[2],'w'))
