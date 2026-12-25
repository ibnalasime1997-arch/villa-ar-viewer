"""Shared text and SVG helpers, and the clause shown under each sub-heading."""
import re,sys
from design import *
import frame as fr
R=run(); F=R['F']; nc,nr=F.nc,F.nr; m2=F.N-1; K=R['knee']; KO=R['kneeo']; A=R['apex']; Sx=R['sec']; FD=R['fd']; uc=R['uc']; gc,gr,gh=R['gc'][0],R['gr'][0],R['gh'][0]
f=lambda x,n=1:(f'{float(x):.{n}f}').replace('-','−')
def t(s): return re.sub(r'`([^`]+)`',r'<bdi class=m dir=ltr>\1</bdi>',s)
p=lambda s,c='':f'<p class="{c}">{t(s)}</p>'
def eq(*l): return '<div class="eq scroll" dir=ltr>'+''.join(f'<div>{x}</div>' for x in l)+'</div>'
def tb(h,rows,cap='',hl=()):
    a=''.join(f'<th>{t(str(x))}</th>' for x in h); b=''.join(f'<tr{" class=hl" if i in hl else ""}>'+''.join(f'<td{" class=name" if j==0 else ""}>{t(str(x))}</td>' for j,x in enumerate(r))+'</tr>' for i,r in enumerate(rows))
    return f'<div class=scroll><table>{"<caption>"+t(cap)+"</caption>" if cap else ""}<thead><tr>{a}</tr></thead><tbody>{b}</tbody></table></div>'
ul=lambda *x:'<ul>'+''.join(f'<li>{t(i)}</li>' for i in x)+'</ul>'
from refs import CITE
USED=set()
ref=lambda s:f'<p class=ref><b>المرجع</b> {t(s)}</p>'
def h3(s):
    USED.add(s); return f'<h3>{t(s)}</h3>'+(ref(CITE[s]) if s in CITE else '')
def sec(id,title,*b,cls=''): return f'<section id="{id}" class="{cls}"><h2>{title}</h2>{"".join(b)}</section>'
fig=lambda svg,cap,w='':f'<figure class="{w}"><div class=scroll>{svg}</div><figcaption>{t(cap)}</figcaption></figure>'
# ---------- SVG -------------
def svg(w,h,b,mw=440): return f'<svg viewBox="0 0 {w} {h}" style="min-width:{mw}px" direction="ltr" role="img">{b}</svg>'
tx=lambda x,y,s,c='',a='middle':f'<text x="{x:.1f}" y="{y:.1f}" class="{c}" text-anchor="{a}">{s}</text>'
ln=lambda x1,y1,x2,y2,c='':f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{c}"/>'
pg=lambda pts,c='':f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" class="{c}"/>'
rc=lambda x,y,w,h,c='':f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" class="{c}"/>'
def arr(x1,y1,x2,y2,c='ld'):
    d=math.hypot(x2-x1,y2-y1); 
    if d<3: return ''
    ux,uy=(x2-x1)/d,(y2-y1)/d; k=min(6,d*.6)
    return ln(x1,y1,x2-ux*k*.7,y2-uy*k*.7,c)+pg([(x2,y2),(x2-ux*k-uy*k*.45,y2-uy*k+ux*k*.45),(x2-ux*k+uy*k*.45,y2-uy*k-ux*k*.45)],c+'f')
def dimh(x1,x2,y,s): return ln(x1,y,x2,y,'dm')+ln(x1-3,y+3,x1+3,y-3,'dm')+ln(x2-3,y+3,x2+3,y-3,'dm')+tx((x1+x2)/2,y-5,s,'d')
def dimv(y1,y2,x,s): return ln(x,y1,x,y2,'dm')+ln(x-3,y1+3,x+3,y1-3,'dm')+ln(x-3,y2+3,x+3,y2-3,'dm')+f'<text transform="translate({x-5:.1f},{(y1+y2)/2:.1f}) rotate(-90)" class=d text-anchor=middle>{s}</text>'
MEM=[((0,0),(0,He)),((0,He),(L/2,Hr)),((L/2,Hr),(L,He)),((L,He),(L,0))]
def loadsvg(kind,vals,labels,title,react=None,nodal=None):
    """vals: per member (qx,qy) kN/m of member length, drawn to common scale 4.6px per kN/m"""
    s=20; ox,oy=100,252; X=lambda q_:(ox+q_[0]*s,oy-q_[1]*s); b=''; sc=4.8
    for (a,c),q_,lb in zip(MEM,vals,labels):
        (x1,y1),(x2,y2)=X(a),X(c)
        if q_ is not None and math.hypot(*q_)>.01:
            l=math.hypot(x2-x1,y2-y1); dx,dy=(c[0]-a[0]),(c[1]-a[1]); d=math.hypot(dx,dy); nx,ny=-dy/d,-dx/d   # outward screen normal (left of path)
            kk=max(sc,13/math.hypot(*q_)); vx,vy=q_[0]*kk,-q_[1]*kk; inward=(vx*nx+vy*ny)<=1e-6; n=max(3,int(l/20)); g=5
            if kind=='D' and a[0]==c[0]: # self weight on columns: axial arrows beside
                for i in range(4): yy=y1+(y2-y1)*(i+.5)/4; xx=x1+(-12 if a[0]==0 else 12); b+=arr(xx,yy-10,xx,yy+10)
            else:
                P=[]
                for i in range(n+1):
                    px,py=x1+(x2-x1)*i/n,y1+(y2-y1)*i/n; ax,ay=px+nx*g,py+ny*g
                    if inward: b+=arr(ax-vx,ay-vy,ax,ay); P.append((ax-vx,ay-vy))
                    else: b+=arr(ax,ay,ax+vx,ay+vy); P.append((ax+vx,ay+vy))
                b+=ln(*P[0],*P[-1],'ld')
            if lb:
                mx,my=(x1+x2)/2,(y1+y2)/2; o=math.hypot(vx,vy)+16
                if a[0]==c[0]: b+=tx(mx+nx*(o+4),my,lb,'v','end' if a[0]==0 else 'start')
                else: b+=tx(mx+nx*o,my+ny*o-4,lb,'v')
        b+=ln(x1,y1,x2,y2,'st')
    for x in(0,L): (u,v)=X((x,0)); b+=pg([(u,v),(u-7,v+11),(u+7,v+11)],'sp')
    if nodal:
        for x in(0,L): (u,v)=X((x,He)); b+=arr(u-48,v,u-6,v); b+=tx(u-50,v-8,nodal,'v')
    return svg(600,282,tx(8,18,title,'tt','start')+b,340)
def lc(k): 
    if k in WP: 
        q_=[(p_*S*(1 if i==0 else math.sin(th) if i==1 else -math.sin(th) if i==2 else -1), 0 if i in(0,3) else -p_*S*math.cos(th)) for i,p_ in enumerate(WP[k])]; return q_,[f(abs(x)*S,2) for x in WP[k]]
def bmd(M,title,sc=.24):
    s=22; ox,oy=80,250; b=''; T=lambda x,y:(ox+x*s,oy-y*s)
    for a,z in((0,nc),(nc,nc+nr),(nc+nr,nc+2*nr),(nc+2*nr,m2)):
        l,c,sn=F.el[a][:3]; P=[]
        for i in range(a,z+1): x,y=T(*F.P[i]); P.append((x+sn*M[i]*sc,y+c*M[i]*sc))
        b+=pg([T(*F.P[a])]+P+[T(*F.P[z])],'bm')
    for a,c in MEM: b+=ln(*T(*a),*T(*c),'st')
    up=lambda v:max(0,-v)*sc
    b+=tx(ox+16+max(0,M[nc])*sc,oy-He*s+62,f(M[nc],0),'v','start')+tx(ox+L*s-16-max(0,M[m2-nc])*sc,oy-He*s+62,f(M[m2-nc],0),'v','end')+tx(ox+L/2*s,oy-Hr*s+max(0,M[nc+nr])*sc+24,f(M[nc+nr],0),'v')
    return svg(600,270,tx(8,18,title,'tt','start')+b,340)
def framesvg(hero=True):
    s=36; ox,oy=70,372; b=''; X=lambda x,y:(ox+x*s,oy-y*s); hc,hr_=.4,.30
    def half(m):
        g=lambda x,y:X(L-x if m else x,y); o=''
        o+=pg([g(-.2,0),g(.2,0),g(.2,7.32),g(-.2,7.32)],'me')
        o+=pg([g(.2,7.04+.153),g(10,9.153),g(10,9-.153),g(.2,7.04-.153)],'me')
        o+=pg([g(.2,7.04-.153),g(2.7,7.54-.153),g(.2,7.04+.153-.586)],'me')
        for d in PUR: x,y=d*math.cos(th),7+d*math.sin(th); u,v=g(x-.2*math.sin(th)-.05*math.sin(th),y+.26); o+=rc(u-2.5,v-2.5,5,5,'pu')
        for d in FLYR[:-1]: x,y=d*math.cos(th),7+d*math.sin(th); a=g(x,y-.15-(.0 if d>2.8 else .02)); c=g(x+.45,y+.31); o+=ln(*a,*c,'fb')
        for y in GIRT: u,v=g(-.29,y); o+=rc(u-2.5,v-2.5,5,5,'pu')
        for y in FLYC[1:]: a=g(.2,y); c=g(-.29,y-.45); o+=ln(*a,*c,'fb')
        o+=pg([g(-.5,-.05),g(.5,-.05),g(.5,-.35),g(-.5,-.35)],'co'); return o
    b+=half(0)+half(1)+ln(*X(10,9.24),*X(10,8.72),'jt')
    b+=dimh(X(0,0)[0],X(20,0)[0],oy+38,'20.00 m')+dimv(X(0,7)[1],oy,ox-32,'7.00 m')+dimv(X(0,9)[1],oy,X(10,0)[0],'9.00 m')
    b+=tx(*X(.5,3.6),'IPE 400','lb','start')+tx(*X(7.0,7.6),'IPE 300','lb')+tx(*X(3.0,6.6),'Haunch 2.5 m','lb','start')+tx(*X(13.6,7.4),'slope 11.31°','lb')
    return svg(860,425,b,0)
def knee_svg():
    s=.42; ox,oy=150,120; b=''; X=lambda x,y:(ox+x*s,oy+y*s)  # mm, y down from top of rafter flange at face
    D=K['D']; T=math.tan(th)
    b+=rc(*X(0,-120),400*s,890*s,'me')+ln(*X(13.5,-120),*X(13.5,770),'th')+ln(*X(386.5,-120),*X(386.5,770),'th')
    b+=rc(*X(-5,-130),410*s,10*s,'pl')
    for y in(0,D-11): b+=rc(*X(13.5,y),373*s,10*s,'pl')
    b+=rc(*X(400,-80),18*s,(D+160)*s,'pl')
    e=880; b+=pg([X(418,0),X(418+e,-e*T),X(418+e,-e*T+306),X(418,306)],'me')
    b+=ln(*X(418,11),*X(418+e,11-e*T),'th')+ln(*X(418,295),*X(418+e,295-e*T),'th')
    yh=lambda x:306+(D-306)*(1-x/2500)-x*T
    b+=pg([X(418,306),X(418+e,306-e*T),X(418+e,yh(e)),X(418,yh(0))],'me')+ln(*X(418,D-11),*X(418+e,yh(e)-11),'th')
    for y in(-40,51,D/2,D-51,D+40):
        u,v=X(400,y); b+=ln(u-24,v,u+18,v,'bo')+rc(u-13,v-5,7.5,10,'bh')+rc(u+8.5,v-5,6,10,'bh')
    b+=tx(*X(462,D+62),'5 rows × 2 M20 8.8','s','start')+tx(*X(200,420),'IPE 400','lb')+tx(*X(900,20),'IPE 300','lb')+tx(*X(820,yh(400)-70),'haunch IPE 300','lb')
    b+=dimv(X(0,0)[1],X(0,D)[1],X(-40,0)[0],f'{D:.0f}')+dimv(X(0,-80)[1],X(0,D+80)[1],X(-150,0)[0],f'PL 170×18×{D+160:.0f}')
    # end plate front view
    ox2=ox+1160*s+90; Y=lambda x,y:(ox2+x*s,oy+y*s)
    b+=rc(*Y(0,-80),170*s,(D+160)*s,'pl')+rc(*Y(10,0),150*s,11*s,'me')+rc(*Y(10,D-11),150*s,11*s,'me')+rc(*Y(81,11),7*s,(D-22)*s,'me')
    for y in(-40,51,D/2,D-51,D+40):
        for x in(40,130): u,v=Y(x,y); b+=f'<circle cx="{u:.1f}" cy="{v:.1f}" r="5" class="bh"/>'
    b+=dimh(Y(40,0)[0],Y(130,0)[0],Y(0,-100)[1],'90')+tx(Y(85,0)[0],Y(0,D+80)[1]+18,'end plate','s')
    return svg(840,470,b,640)
def apex_svg():
    s=.42; ox,oy=330,70; b=''; X=lambda x,y:(ox+x*s,oy+y*s); T=math.tan(th); D=A['D']
    for m in(-1,1):
        b+=pg([X(m*16,0),X(m*700,680*T),X(m*700,680*T+D),X(m*16,D)],'me')+ln(*X(m*16,11),*X(m*700,680*T+11),'th')+ln(*X(m*16,D-11),*X(m*700,680*T+D-11),'th')+rc(*X(0 if m>0 else -16,-10),16*s,(D+90)*s,'pl')
    for y in(51,D-51,D+40): u,v=X(0,y); b+=ln(u-22,v,u+22,v,'bo')+rc(u-17,v-5,7,10,'bh')+rc(u+10,v-5,7,10,'bh')
    b+=tx(*X(-430,270),'IPE 300','lb')+tx(*X(430,270),'IPE 300','lb')+dimv(X(0,0)[1],X(0,D)[1],X(-740,0)[0],f'{D:.0f}')+tx(330,262,'2 PL 170×16×396, 6 M20 8.8','s')
    return svg(660,275,b,480)
def base_svg():
    s=.45; ox,oy=60,40; b=''; X=lambda x,y:(ox+x*s,oy+y*s)
    b+=rc(*X(0,300),700*s,330*s,'co')+rc(*X(125,270),450*s,30*s,'gr')+rc(*X(125,250),450*s,20*s,'pl')+rc(*X(150,0),400*s,250*s,'me')+ln(*X(163,0),*X(163,250),'th')+ln(*X(537,0),*X(537,250),'th')
    for x in(250,450): b+=ln(*X(x,205),*X(x,600),'bo')+rc(X(x,0)[0]-7,X(0,232)[1],14,8,'bh')+rc(X(x,0)[0]-9,X(0,592)[1],18,5,'bh')
    b+=tx(*X(350,120),'IPE 400','lb')+tx(*X(715,290),'grout 30','s','start')+tx(*X(715,262),'PL 450×220×16','s','start')+tx(*X(715,480),'4 M20, embed 500','s','start')+dimh(X(250,0)[0],X(450,0)[0],X(0,660)[1],'200')
    ox=ox2=530; Y=lambda x,y:(ox2+x*s,oy+60+y*s)
    b+=rc(*Y(0,0),700*s*.9,500*s*.9,'co')
    k=.9; Y=lambda x,y:(ox2+x*s*k,oy+60+y*s*k)
    b+=rc(*Y(125,140),450*s*k,220*s*k,'pl')+rc(*Y(150,160),13.5*s*k,180*s*k,'mf')+rc(*Y(536,160),13.5*s*k,180*s*k,'mf')+rc(*Y(163,245),374*s*k,9*s*k,'mf')
    for x in(250,450):
        for y in(190,310): u,v=Y(x,y); b+=f'<circle cx="{u:.1f}" cy="{v:.1f}" r="5" class="bh"/>'
    b+=dimh(Y(0,0)[0],Y(700,0)[0],Y(0,-15)[1],'700')+dimv(Y(0,0)[1],Y(0,500)[1],Y(-12,0)[0],'500')+tx(Y(350,0)[0],Y(0,540)[1],'plan','s')
    return svg(840,370,b,640)
def plan_svg():
    s=12.4; ox,oy=50,40; b=''; X=lambda x,y:(ox+x*s,oy+y*s)
    for i in range(13): b+=ln(*X(5*i,0),*X(5*i,20),'st')+tx(X(5*i,0)[0],oy-14,str(i+1),'v')
    for y in(0,20): b+=ln(*X(0,y),*X(60,y),'es')
    for d in PUR:
        for y in(d*math.cos(th),20-d*math.cos(th)): b+=ln(*X(0,y),*X(60,y),'th')
    for y in(5,15):
        for bx in(0,55): b+=ln(*X(bx,y),*X(bx+5,y),'es')
    for bx in(0,55):
        for y in(0,5,10,15): b+=ln(*X(bx,y),*X(bx+5,y+5),'br')+ln(*X(bx+5,y),*X(bx,y+5),'br')
    b+=dimh(X(0,0)[0],X(60,0)[0],X(0,20)[1]+28,'12 bays × 5 m = 60 m')+dimv(X(0,0)[1],X(0,20)[1],ox-16,'20 m')
    oy2=370; Z=lambda x,y:(ox+x*s,oy2+(9-y)*s)
    for i in range(13): b+=ln(*Z(5*i,0),*Z(5*i,7),'st')
    b+=ln(*Z(0,7),*Z(60,7),'es')+ln(*Z(0,9),*Z(60,9),'th')
    for g_ in GIRT: b+=ln(*Z(0,g_),*Z(60,g_),'th')
    for bx in(0,55): b+=ln(*Z(bx,0),*Z(bx+5,7),'br')+ln(*Z(bx+5,0),*Z(bx,7),'br')
    b+=tx(X(30,0)[0],oy2+9*s+22,'side elevation','s')
    return svg(840,510,b,640)
