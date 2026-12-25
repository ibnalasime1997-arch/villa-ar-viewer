"""Drawing set S-01..S-09. Every sheet is an A3 landscape SVG in paper millimetres; views map real mm to paper at the stated scale."""
import math
from design import PUR,FLYR,GIRT,FLYC,th
T=math.tan(th); C_=math.cos(th); N=lambda v:f'{v:.2f}'
class Sheet:
    def __init__(s,no,title,ar): s.no,s.title,s.ar,s.b=no,title,ar,[]
    def ln(s,p,q,c='m'): s.b.append(f'<line x1="{N(p[0])}" y1="{N(p[1])}" x2="{N(q[0])}" y2="{N(q[1])}" class="{c}"/>')
    def pg(s,P,c='fs'): s.b.append(f'<polygon points="{" ".join(N(x)+","+N(y) for x,y in P)}" class="{c}"/>')
    def ci(s,p,r,c='fb'): s.b.append(f'<circle cx="{N(p[0])}" cy="{N(p[1])}" r="{N(r)}" class="{c}"/>')
    def tx(s,p,t,c='t',a='middle',rot=0):
        r=f' transform="rotate({N(rot)} {N(p[0])} {N(p[1])})"' if rot else ''
        s.b.append(f'<text x="{N(p[0])}" y="{N(p[1])}" class="{c}" text-anchor="{a}"{r}>{t}</text>')
    def rect(s,V,x,y,w,h,c='fs'): s.pg([V(x,y),V(x+w,y),V(x+w,y+h),V(x,y+h)],c)
    def dim(s,p,q,off,t,gap=1.5):
        """aligned dimension between paper points p,q; off = signed paper offset along the left normal"""
        dx,dy=q[0]-p[0],q[1]-p[1]; d=math.hypot(dx,dy); ux,uy=dx/d,dy/d; nx,ny=uy,-ux; sg=1 if off>0 else -1
        a=(p[0]+nx*off,p[1]+ny*off); b=(q[0]+nx*off,q[1]+ny*off)
        for o,e in((p,a),(q,b)): s.ln((o[0]+nx*gap*sg,o[1]+ny*gap*sg),(e[0]+nx*1.3*sg,e[1]+ny*1.3*sg),'h')
        s.ln(a,b,'h')
        for e in(a,b): s.ln((e[0]-(ux+nx)*.9,e[1]-(uy+ny)*.9),(e[0]+(ux+nx)*.9,e[1]+(uy+ny)*.9),'m')
        an=math.degrees(math.atan2(uy,ux)); 
        if an>90.1 or an<=-90: an+=180
        r=math.radians(an); up=(math.sin(r),-math.cos(r)); s.tx(((a[0]+b[0])/2+up[0]*1,(a[1]+b[1])/2+up[1]*1),t,'d',rot=an)
    def chain(s,pts,off,labels): [s.dim(p,q,off,l) for p,q,l in zip(pts,pts[1:],labels)]
    def lead(s,p,q,*t,a='start'):
        """leader from object p to text at q"""
        e=2 if a=='start' else -2; s.ln(p,q,'h'); s.ln(q,(q[0]+e,q[1]),'h'); s.ci(p,.55,'dot')
        for i,l in enumerate(t): s.tx((q[0]+e*1.4,q[1]+1+i*4),l,'t',a)
    def view(s,p,n,sc): s.tx(p,n,'vt'); w=len(n)*1.15; s.ln((p[0]-w,p[1]+1.3),(p[0]+w,p[1]+1.3),'m'); s.tx((p[0],p[1]+5.2),sc,'d')
    def bub(s,p,t): s.ci(p,3.6,'bub'); s.tx((p[0],p[1]+1.2),t,'g')
    def lev(s,p,t,a='start'): e=1 if a=='start' else -1; s.pg([p,(p[0]+1.8*e,p[1]-2.4),(p[0]-1.8*e,p[1]-2.4)],'bub'); s.ln(p,(p[0]+17*e,p[1]),'h'); s.tx((p[0]+3*e,p[1]-1),t,'d',a)
    def bolt(s,V,x,y,l1,l2,half=8):
        """bolt along x through real x-l1..x+l2 at height y"""
        s.pg([V(x-l1,y-half*.55),V(x+l2,y-half*.55),V(x+l2,y+half*.55),V(x-l1,y+half*.55)],'fb')
        for a,b in((x-l1,x-l1+half*1.4),(x+l2-half*1.6,x+l2)): s.pg([V(a,y-half*1.7),V(b,y-half*1.7),V(b,y+half*1.7),V(a,y+half*1.7)],'fb')
    def table(s,x,y,cols,rows,h=5.6):
        W=sum(cols)
        for i,r in enumerate(rows):
            yy=y+i*h; s.ln((x,yy),(x+W,yy),'m' if i<2 else 'h'); xx=x
            for w,c in zip(cols,r): s.tx((xx+1.6,yy+h-1.7),c,'th' if i==0 else 't','start'); xx+=w
        s.ln((x,y+len(rows)*h),(x+W,y+len(rows)*h),'m'); xx=x
        for w in [0]+list(cols): xx+=w; s.ln((xx,y),(xx,y+len(rows)*h),'h')
    def notes(s,x,y,l,title='Notes'): s.tx((x,y),title,'th','start'); [s.tx((x,y+5+i*4.6),t,'t','start') for i,t in enumerate(l)]
    def svg(s):
        f=(f'<rect x="6" y="6" width="408" height="285" class="fr"/><line x1="6" y1="272" x2="414" y2="272" class="k"/>'+''.join(f'<line x1="{x}" y1="272" x2="{x}" y2="291" class="m"/>' for x in(150,300,372))
         +f'<text x="10" y="280" class="vt" text-anchor="start">Portal frame building 20 × 60 m</text><text x="10" y="286.5" class="t" text-anchor="start">Frames S275 · tubes Fy 275 · bolts 8.8 · electrodes E70 · f′c 25 MPa</text>'
         +f'<text x="154" y="280" class="vt" text-anchor="start">{s.title}</text><text x="296" y="287" class="ar" direction="rtl" text-anchor="start">{s.ar}</text>'
         +f'<text x="304" y="279.5" class="t" text-anchor="start">Design drawing for review</text><text x="304" y="284.5" class="t" text-anchor="start">Not for fabrication before a licensed</text><text x="304" y="288.7" class="t" text-anchor="start">engineer approves it</text><text x="393" y="285" class="no" text-anchor="middle">{s.no}</text>')
        return f'<svg class="sheet" viewBox="0 0 420 297" direction="ltr" role="img" aria-label="{s.no} {s.title}"><rect width="420" height="297" class="pp"/>{f}{"".join(s.b)}</svg>'
vw=lambda ox,oy,sc:(lambda x,y:(ox+x/sc,oy-y/sc))
def s01():
    s=Sheet('S-01','Roof framing plan and side elevation','مسقط السقف والواجهة الجانبية'); V=vw(62,150,200)
    for i in range(13): x=5000*i; s.ln(V(x,20000),(V(x,0)[0],V(0,20000)[1]-9),'c'); s.bub((V(x,0)[0],V(0,20000)[1]-12.6),str(i+1)); s.ln(V(x,0),V(x,20000),'k')
    for y,n in zip(range(0,20001,5000),'ABCDE'): s.ln((V(0,0)[0]-12,V(0,y)[1]),V(0,y),'c'); s.bub((V(0,0)[0]-15.6,V(0,y)[1]),n)
    for d in PUR:
        y=d*C_*1000
        for z in(y,20000-y): s.ln(V(0,z),V(60000,z),'p')
    for y in(0,20000): s.ln(V(0,y),V(60000,y),'m2')
    for i in range(12): s.ln(V(5000*i+2500,100),V(5000*i+2500,19900),'sr')
    for b in(0,55000):
        for y in(5000,15000): s.ln(V(b,y),V(b+5000,y),'m2')
        for y in(0,5000,10000,15000): s.ln(V(b,y),V(b+5000,y+5000),'br'); s.ln(V(b+5000,y),V(b,y+5000),'br')
    s.chain([V(5000*i,0) for i in range(13)],-9,['5000']*12); s.dim(V(0,0),V(60000,0),-17,'12 × 5000 = 60000')
    s.chain([V(60000,5000*i) for i in range(5)],-8,['5000']*4); s.dim(V(60000,0),V(60000,20000),-16,'20000')
    s.view((212,182),'Roof framing plan','1:200')
    s.lead(V(27500,17000),(202,24),'sag rod Ø12, mid-span of every bay'); s.lead(V(42000,PUR[3]*C_*1000),(274,24),'roof purlin RHS 120×60×3 at 1000 along slope'); s.lead(V(2000,17000),(66,24),'roof X-brace L50×50×5'); s.lead(V(3000,15000),(140,24),'strut RHS 160×80×3')
    W=vw(62,247,200)
    for i in range(13): s.ln(W(5000*i,0),W(5000*i,7000),'k')
    s.ln(W(0,7000),W(60000,7000),'m2'); s.ln(W(0,9000),W(60000,9000),'m'); [s.ln(W(x,7000),W(x,9000),'h') for x in(0,60000)]
    for g in GIRT: s.ln(W(0,g*1000),W(60000,g*1000),'p')
    for b in(0,55000): s.ln(W(b,0),W(b+5000,7000),'br'); s.ln(W(b+5000,0),W(b,7000),'br')
    s.ln(W(-1500,0),W(61500,0),'m'); s.lev((W(61500,0)[0],W(0,0)[1]),'±0.000'); s.lev((W(61500,0)[0],W(0,7000)[1]),'+7.000'); s.lev((W(61500,0)[0],W(0,9000)[1]),'+9.000')
    s.lead(W(17000,7000),(150,196),'eave strut RHS 160×80×3'); s.lead(W(23000,GIRT[1]*1000),(210,196),'wall girt RHS 150×75×3'); s.lead(W(56000,1400),(290,196),'wall X-brace L60×60×6')
    s.view((212,257),'Side elevation, axes A and E','1:200'); return s.svg()
def s02():
    s=Sheet('S-02','Typical frame, axes 1 to 13','الفريم النموذجي'); V=vw(76,205,75)
    ry=lambda x:7000+min(x,20000-x)*T
    for m in(0,1):
        X=(lambda x:20000-x) if m else (lambda x:x); W=lambda x,y,X=X:V(X(x),y)
        s.pg([W(-200,0),W(200,0),W(200,7323),W(-200,7323)]); [s.ln(W(a,0),W(a,7323),'h') for a in(-186.5,186.5)]
        s.pg([W(200,ry(200)+153),W(10000,9153),W(10000,8847),W(200,ry(200)-153)]); s.pg([W(200,ry(200)-153),W(2700,ry(2700)-153),W(200,ry(200)+153-586)])
        for d in PUR: x,y=d*1000*C_,7000+d*1000*math.sin(th); a=[(x+u*C_-v*math.sin(th),y+u*math.sin(th)+v*C_) for u,v in((-30,150),(30,150),(30,270),(-30,270))]; s.pg([W(*q) for q in a],'tu')
        for g in GIRT: s.pg([W(-200,g*1000-37),W(-350,g*1000-37),W(-350,g*1000+37),W(-200,g*1000+37)],'tu')
        for d in FLYR[:-1]:
            x,y=d*1000*C_,7000+d*1000*math.sin(th); k=max(0,(2700-x)/2500)*280; s.ln(W(x+(150+k)*math.sin(th),y-(150+k)*C_),W(x-150*math.sin(th),y+150*C_),'fl')
        for g in FLYC[1:]: s.ln(W(-200,g*1000),W(200,g*1000),'fl')
        s.pg([W(-350,-30),W(350,-30),W(350,-880),W(-350,-880)],'cn'); s.pg([W(-1200,-880),W(1200,-880),W(1200,-1280),W(-1200,-1280)],'cn')
    s.ln(V(10000,8847-90),V(10000,9170),'k'); s.ln(V(0,-1500),V(0,7700),'c'); s.ln(V(20000,-1500),V(20000,7700),'c')
    s.bub((V(0,0)[0],229),'A'); s.bub((V(20000,0)[0],229),'E')
    s.dim(V(0,-1280),V(20000,-1280),-15,'20000')
    nrm=lambda d,o:(V(d*1000*C_-o*math.sin(th),0)[0],V(0,7000+d*1000*math.sin(th)+o*C_)[1]); P=[nrm(d,280) for d in PUR]
    s.chain(P,7,['1000']*10); s.dim(nrm(0,280),nrm(10.198,280),15,'10198 along slope')
    ys=[0]+[g*1000 for g in GIRT]+[7000]; s.chain([V(-350,y) for y in ys],10,[f'{b-a:.0f}' for a,b in zip(ys,ys[1:])]); s.dim(V(-350,0),V(-350,7000),19,'7000')
    r=356
    for y,t in((0,'±0.000'),(7000,'+7.000 eave axis'),(9000,'+9.000 ridge axis')): s.lev((r,V(0,y)[1]),t)
    s.dim(V(200,6500),V(2700,6500),-6,'haunch 2500'); s.dim(V(18900,0),V(18900,6607),-3,'6607 clear under haunch')
    s.lead(V(0,2500),(110,170),'column IPE 400'); s.lead(V(6600,ry(6600)),(160,128),'rafter IPE 300, slope 1:5 (11.31°)'); s.lead(V(1900,7150),(110,118),'haunch cut from IPE 300')
    a=nrm(6.1,-100); s.lead(a,(150,146),'fly brace L50×50×5 (green) at purlins','1.1, 2.1, 3.1, 6.1, 9.1 m and at ridge'); s.lead(V(100,3350),(110,184),'fly brace at girts 3.35 and 6.60 m')
    s.lead(V(20000,7100),(275,150),'knee: see S-04',a='end'); s.lead(V(10000,8950),(222,140),'apex: see S-05'); s.lead(V(20000,-10),(275,196),'base and footing: see S-06',a='end')
    s.view((210,250),'Frame elevation','1:75'); s.notes(226,164,['Dimensions in mm. Analysis model follows member axes.','±0.000 is the underside of the base plate.','End frames 1 and 13 use the same sections.'])
    return s.svg()
def s03():
    s=Sheet('S-03','Gable elevation and wall bracing bay','واجهة الجملون وباكية التربيط'); V=vw(48,150,100); ry=lambda x:7000+min(x,20000-x)*T
    for m in(0,1):
        X=(lambda x:20000-x) if m else (lambda x:x); W=lambda x,y,X=X:V(X(x),y)
        s.pg([W(-200,0),W(200,0),W(200,7323),W(-200,7323)]); s.pg([W(200,ry(200)+153),W(10000,9153),W(10000,8847),W(200,ry(200)-153)]); s.pg([W(200,ry(200)-153),W(2700,ry(2700)-153),W(200,ry(200)+153-586)])
    for x in(5000,10000,15000): s.pg([V(x-60,0),V(x+60,0),V(x+60,ry(x)-160),V(x-60,ry(x)-160)])
    for g in GIRT: 
        for a in range(0,20000,5000): s.pg([V(a+(200 if a==0 else 60),g*1000-37),V(a+5000-(200 if a==15000 else 60),g*1000-37),V(a+5000-(200 if a==15000 else 60),g*1000+37),V(a+(200 if a==0 else 60),g*1000+37)],'tu')
    x0=(8200-7000)/T; s.pg([V(7000,8163),V(13000,8163),V(13000,8237),V(7000,8237)],'tu')
    s.ln(V(-1000,0),V(21000,0),'m'); s.chain([V(5000*i,0) for i in range(5)],-9,['5000']*4); s.dim(V(0,0),V(20000,0),-17,'20000')
    ys=[0]+[g*1000 for g in GIRT]+[8200,9000]; s.chain([V(20350,y) for y in ys],-8,[f'{b-a:.0f}' for a,b in zip(ys,ys[1:])])
    for x,n in zip(range(0,20001,5000),'ABCDE'): s.bub((V(x,0)[0],40),n)
    s.lead(V(5000,2600),(116,26),'gable post IPE 240'); s.lead(V(15500,GIRT[2]*1000),(208,26),'girt RHS 150×75×3'); s.lead(V(10000,8800),(162,26),'slotted top bolt')
    s.view((148,182),'Gable elevation, axes 1 and 13 (gates not shown)','1:100')
    W=vw(300,150,60)
    for x in(0,5000): s.pg([W(x-90,0),W(x+90,0),W(x+90,7323),W(x-90,7323)])
    s.pg([W(90,6960),W(4910,6960),W(4910,7040),W(90,7040)],'tu')
    for a,b in(((90,250),(4910,6850)),((4910,250),(90,6850))): s.ln(W(*a),W(*b),'br2')
    s.ln(W(-500,0),W(5500,0),'m'); s.dim(W(0,0),W(5000,0),-9,'5000'); s.dim(W(5090,0),W(5090,7000),-7,'7000'); s.ci(W(2500,3550),1.3,'fb')
    s.lead(W(1300,1905),(305,92),'L60×60×6 each way'); s.lead(W(2500,3550),(328,126),'1 M16 at crossing'); s.lead(W(2500,7000),(330,22),'eave strut RHS 160×80×3'); s.lead(W(200,330),(318,140),'gusset PL 10, S-08')
    s.bub((W(0,0)[0],172),'1'); s.bub((W(5000,0)[0],172),'2'); s.view((342,184),'Wall bracing bay','1:60')
    s.tx((14,205),'Gable post connections','vt','start'); s.table(14,210,[34,92,92],[['Item','Base','Top'],['Plate','PL 280×160×12, 2 M20 anchors on footing F3','PL 10 welded to rafter bottom flange'],['Bolts','shear 35 kN total, 18 kN per anchor','2 M16 8.8 in vertical slots 18×50'],['Purpose','pinned, slab tie carries the shear','passes wind thrust only, never roof load']])
    s.notes(246,207,['The first and last bays carry all longitudinal wind.','Keep gates out of the braced bays, or move both roof and','wall bracing together to another bay.','Extra gable girt at +8.200 closes the top panel.'])
    return s.svg()
def s04(D,Hd):
    s=Sheet('S-04','Detail 1: knee connection','تفصيلة الركبة'); V0=vw(58,72,5); V=lambda x,y:V0(x,-y)     # y down from rafter top at column face
    e=780; R=lambda x,y,w,h,c='fs': s.pg([V(x,y),V(x+w,y),V(x+w,y+h),V(x,y+h)],c); yh=lambda x:306+(D-306)*(1-x/2500)-x*T
    R(0,-130,400,900); [s.ln(V(a,-130),V(a,770),'h') for a in(13.5,386.5)]; R(-10,-140,420,10,'pl')
    for y in(0,D-13): R(13.5,y-2,373,15,'pl')
    R(400,-80,18,D+160,'pl'); s.pg([V(418,0),V(418+e,-e*T),V(418+e,306-e*T),V(418,306)]); s.ln(V(418,11),V(418+e,11-e*T),'h'); s.ln(V(418,295),V(418+e,295-e*T),'h')
    s.pg([V(418,306),V(418+e,306-e*T),V(418+e,yh(e)),V(418,D)]); s.ln(V(418,D-11),V(418+e,yh(e)-11),'h')
    B=[-40,D-1.5*10.9-40 and 51,D/2,D-51,D+40]
    for y in B: s.bolt(V,402,y,38,42)
    s.ln(V(200,-175),V(200,762),'c')
    s.dim(V(0,770),V(400,770),-6,'400'); s.dim(V(0,0),V(0,D),-9,f'{D:.0f}'); s.dim(V(0,-80),V(0,D+80),-18,f'end plate {D+160:.0f}')
    s.lead(V(200,-135),(84,30),'cap plate PL 10'); s.lead(V(120,6),(54,36),'stiffener PL 80×15,','both sides of web',a='end'); s.lead(V(60,D-5),(54,234),'stiffener PL 80×15,','both sides of web',a='end'); s.lead(V(200,250),(88,128),'IPE 400',a='end'); 
    s.lead(V(409,-60),(158,36),'end plate PL 170×18'); s.lead(V(434,D+40),(160,206),'10 M20 8.8, holes Ø22, snug then pretension'); s.lead(V(900,-60),(250,40),'IPE 300'); s.lead(V(900,yh(482)-70),(225,186),'haunch cut from IPE 300'); s.lead(V(424,2),(178,45),'flange weld 8 mm fillet, both faces'); s.lead(V(422,170),(172,146),'web weld 6 mm fillet, both faces'); s.lead(V(800,306-382*T),(236,124),'haunch to rafter 6 mm fillet, continuous')
    s.view((118,238),'Section on frame axis','1:5')
    W0=vw(318,72,5); W=lambda x,y:W0(x,-y); Q=lambda x,y,w,h,c='fs': s.pg([W(x,y),W(x+w,y),W(x+w,y+h),W(x,y+h)],c)
    Q(0,-80,170,D+160,'pl'); Q(10,0,150,11); Q(10,D-11,150,11); Q(81.5,11,7,D-22)
    for y in B:
        for x in(40,130): s.ci(W(x,y),2.2,'fb')
    ys=[-80]+B+[D+80]; s.chain([W(170,y) for y in ys],8,[f'{b-a:.0f}' for a,b in zip(ys,ys[1:])]); s.chain([W(x,-80) for x in(0,40,130,170)],6,['40','90','40']); s.view((335,238),'End plate front','1:5')
    s.table(170,212,[52,34,20],[['Check (combo 3c)','Value','Ratio'],['Moment at face','268 kN·m',''],['Bolt tension','336 kN·m','0.80'],['End plate','16.7 of 18 mm','0.86'],['Column flange','13.2 of 13.5','0.95'],['Panel zone','467 / 511 kN','0.91'],['Stiffeners','326 / 408 kN','0.80']])
    s.notes(290,250,['Same detail mirrored on axis E. The bolt group is symmetric','because wind uplift reverses the moment.','Do not omit the stiffeners: without them the flange fails.']); return s.svg()
def s05(D):
    s=Sheet('S-05','Detail 2: apex connection','تفصيلة القمة'); V0=vw(150,80,4); V=lambda x,y:V0(x,-y); e=430
    for m in(-1,1):
        s.pg([V(m*16,0),V(m*e,(e-16)*T),V(m*e,(e-16)*T+D),V(m*16,D)]); s.ln(V(m*16,11),V(m*e,(e-16)*T+11),'h'); s.ln(V(m*16,D-11),V(m*e,(e-16)*T+D-11),'h'); s.pg([V(0,-10),V(m*16,-10),V(m*16,D+80),V(0,D+80)],'pl')
        a=[(m*(100+u*C_)-0,(100+u*C_-16)*T-0) for u in(-30,30)]; q=[V(a[0][0],a[0][1]),V(a[1][0],a[1][1]),V(a[1][0]+m*120*math.sin(th),a[1][1]-120*C_),V(a[0][0]+m*120*math.sin(th),a[0][1]-120*C_)]; s.pg(q,'tu')
    B=[51,D-51,D+40]
    for y in B: s.bolt(V,0,y,46,46)
    s.ln(V(0,-60),V(0,D+92),'c'); s.dim(V(-e,(e-16)*T),V(-e,(e-16)*T+D),-7,f'{D:.0f}'); s.dim(V(-16,D+80),V(16,D+80),-9,'2 × 16')
    s.lead(V(-250,235*T+150),(66,150),'IPE 300'); s.lead(V(8,D+70),(172,204),'2 PL 170×16×'+f'{D+90:.0f}'); s.lead(V(40,D+40),(186,196),'6 M20 8.8, holes Ø22'); s.lead(V(20,D-4),(200,188),'flange weld 8 mm fillet; web 6 mm'); s.lead(V(130,-60),(190,40),'ridge purlins 120×60×3, tied together at mid-span'); s.lead(V(-125,-60),(100,40),'purlin',a='end')
    s.view((150,218),'Section on frame axis','1:4')
    W0=vw(318,80,4); W=lambda x,y:W0(x,-y); Q=lambda x,y,w,h,c='fs': s.pg([W(x,y),W(x+w,y),W(x+w,y+h),W(x,y+h)],c)
    Q(0,-10,170,D+90,'pl'); Q(10,0,150,11); Q(10,D-11,150,11); Q(81.5,11,7,D-22)
    for y in B:
        for x in(40,130): s.ci(W(x,y),2.75,'fb')
    ys=[-10]+B+[D+80]; s.chain([W(170,y) for y in ys],8,[f'{b-a:.0f}' for a,b in zip(ys,ys[1:])]); s.chain([W(x,-10) for x in(0,40,130,170)],6,['40','90','40']); s.view((340,218),'End plate front','1:4')
    s.notes(20,240,['The plate extends below the rafter because gravity load puts the bottom in tension (86 kN·m, ratio 0.50).','Wind uplift reverses it to 39 kN·m; the top bolt row alone carries that (ratio 0.54).','Plates stay 16 mm: they also balance the kink of the rafter flanges at the ridge.']); return s.svg()
def s06():
    s=Sheet('S-06','Detail 3: column base and footing','قاعدة العمود والقاعدة الخرسانية'); V=vw(30,90,8)
    s.rect(V,0,-560,700,530,'cn'); s.rect(V,125,-30,450,30,'gr'); s.rect(V,125,0,450,16,'pl'); s.rect(V,150,16,400,330); [s.ln(V(a,16),V(a,346),'h') for a in(163.5,536.5)]
    for x in(250,450): s.pg([V(x-10,-530),V(x+10,-530),V(x+10,75),V(x-10,75)],'fb'); s.rect(V,x-16,16,32,34,'fb'); s.rect(V,x-25,-530,50,16,'fb')
    s.dim(V(250,-560),V(450,-560),-6,'200'); s.dim(V(700,-530),V(700,-30),8,'500 embed'); s.dim(V(125,16),V(575,16),50,'450')
    s.lead(V(350,250),(120,52),'IPE 400'); s.lead(V(560,8),(120,76),'base plate PL 450×220×16'); s.lead(V(560,-15),(120,86),'non-shrink grout 30'); s.lead(V(450,-300),(128,112),'4 M20 grade 4.6, headed,','plate washer at bottom')
    s.view((74,178),'Base elevation','1:8')
    W=vw(200,112,5); s.rect(W,0,0,700,500,'cn'); s.rect(W,125,140,450,220,'pl'); s.rect(W,150,160,13.5,180,'sd'); s.rect(W,536.5,160,13.5,180,'sd'); s.rect(W,163.5,245.7,373,8.6,'sd')
    for x in(250,450):
        for y in(190,310): s.ci(W(x,y),2,'fb')
    s.chain([W(x,0) for x in(0,125,250,450,575,700)],-7,['125','125','200','125','125']); s.dim(W(0,0),W(700,0),-15,'700'); s.chain([W(0,y) for y in(0,190,310,500)],7,['190','120','190']); s.dim(W(0,0),W(0,500),15,'500')
    s.lead(W(540,300),(352,20),'flange weld 6 mm fillet'); s.view((270,140),'Pedestal and base plate plan','1:5')
    F=vw(230,222,20); s.rect(F,-1200,-400,2400,400,'cn'); s.rect(F,-350,0,700,850,'cn'); s.ln(F(-1900,770),F(-350,770),'m'); s.ln(F(350,770),F(1900,770),'m'); s.rect(F,-225,850,450,46,'pl'); s.rect(F,-200,896,400,300)
    for x in(-270,-90,90,270): s.ln(F(x,-330),F(x,800),'rb')
    for y in(-330,-70): s.ln(F(-1130,y),F(1130,y),'rb')
    for x in range(-1050,1100,200): s.ci(F(x,-345),.6,'dot'); s.ci(F(x,-55),.6,'dot')
    for y in range(60,820,150): s.ln(F(-300,y),F(300,y),'rb')
    s.dim(F(-1200,-400),F(1200,-400),-7,'L = 2400 (frame span direction)'); s.dim(F(1200,-400),F(1200,0),-7,'400'); s.dim(F(1200,0),F(1200,850),-7,'850'); s.dim(F(-1200,-400),F(-1200,770),8,'1170 below ground')
    s.lead(F(270,600),(316,176),'8 Ø16, ties Ø10 at 150'); s.lead(F(700,-70),(316,198),'Ø14 at 200, top and bottom, both ways'); s.lead(F(100,790),(316,186),'2 Ø10 hairpins around anchors'); s.view((230,257),'Footing section','1:20')
    s.table(14,196,[22,62,46],[['Mark','Size L × B × H','Where'],['F1','2400 × 1500 × 400','axes 3 to 11'],['F2','2400 × 1800 × 400','axes 1, 2, 12, 13'],['F3','1200 × 1200 × 400','gable posts']])
    s.notes(14,228,['Tie every pedestal to the floor slab with','hairpin bars. The slab resists sliding.','Soil 150 kPa assumed: confirm by report.']); return s.svg()
def s07():
    s=Sheet('S-07','Details 4 to 6: purlins, sag rods, fly braces','تفاصيل المدادات والـ Sag rod والـ Fly brace'); R=s.rect
    V=vw(62,84,2.5)
    R(V,-110,-11,290,11); s.tx(V(35,-24),'rafter top flange (drawn level)','t')
    R(V,0,0,60,120,'tu'); R(V,3,3,54,114,'wh'); R(V,60,0,8,100,'pl'); R(V,68,0,92,8,'pl')
    for y in(35,75): s.bolt(V,34,y,44,48,5)
    s.dim(V(0,120),V(60,120),6,'60'); s.dim(V(0,0),V(0,120),16,'120'); s.chain([V(160,y) for y in(0,35,75,100)],-7,['35','40','25'])
    s.lead(V(30,118),(94,20),'RHS 120×60×3, cap both ends'); s.lead(V(-6,75),(44,20),'2 M12 8.8',a='end'); s.lead(V(64,95),(98,29),'cleat L100×100×8,','length 100'); s.lead(V(110,8),(112,58),'6 mm fillet')
    s.view((76,106),'Detail 4: purlin on rafter','1:2.5')
    V=vw(190,84,2.5)
    for x0 in(0,190): R(V,x0,0,60,120,'tu'); R(V,x0+3,3,54,114,'wh')
    s.pg([V(-70,56),V(300,56),V(300,64),V(-70,64)],'fb')
    for x in(-9,60,181,250): R(V,x,48,9,24,'fb')
    s.dim(V(30,0),V(220,0),-8,'1000 (drawn broken)'); s.dim(V(-70,0),V(-70,60),6,'60'); s.lead(V(120,60),(226,30),'sag rod Ø12, hole Ø14 at mid-depth'); s.lead(V(64,68),(226,20),'nut and washer on each face'); s.view((240,106),'Detail 5: sag rod at purlin mid-span','1:2.5')
    V=vw(124,190,6)   # section across the rafter; purlins run left and right
    R(V,-75,-150,150,10.7); R(V,-75,139.3,150,10.7); R(V,-3.55,-139.3,7.1,278.6); R(V,-560,150,555,120,'tu'); R(V,5,150,555,120,'tu')
    R(V,-335,110,75,40,'pl'); s.pg([V(-70,-139),V(-8,-139),V(-8,-85),V(-70,-85)],'pl')
    d=17.7; p,q=(-24,-127),(-311,143); s.pg([V(p[0]-d,p[1]-d),V(p[0]+d,p[1]+d),V(q[0]+d,q[1]+d-14),V(q[0]-d,q[1]-d)],'an')
    for q in((-39,-112),(-297,130)): s.ci(V(*q),1.4,'fb')
    s.dim(V(-560,150),V(-560,270),4,'120'); s.dim(V(75,-150),V(75,150),-6,'300'); s.lead(V(-170,10),(62,212),'fly brace L50×50×5 at 45°',a='end'); s.lead(V(-300,120),(58,190),'PL 8 welded under tube, 1 M16',a='end'); s.lead(V(-39,-112),(84,228),'PL 8 on bottom flange, 1 M16',a='end'); s.lead(V(60,-145),(150,226),'inner flange, held against buckling'); s.lead(V(300,210),(182,140),'purlin RHS 120×60×3')
    s.view((124,248),'Detail 6: fly brace, section across rafter','1:6')
    s.notes(240,140,['The fly brace runs along the building, not in the frame plane.','It stops the inner flange moving sideways when that flange is','in compression. Design force 2% of flange force = 14 kN.','Rafter positions along slope: 1.1, 2.1, 3.1, 6.1, 9.1 m and ridge.','Column positions: 3.35 and 6.60 m.','Never drill the 3 mm tube wall for the brace: weld PL 8 instead.','','Sag rods stay continuous from eave to ridge on both slopes.','Tie the two ridge purlins together at every sag-rod line.','','Wall girts RHS 150×75×3 use the same cleat with 2 M12.']); return s.svg()
def s08():
    s=Sheet('S-08','Details 7 and 8: bracing connections','تفاصيل وصلات التربيط')
    def end(V,b,t,ang,L,names):
        ca,sa=math.cos(ang),math.sin(ang); P=lambda u,v:V(names[0]+u*ca-v*sa,names[1]+u*sa+v*ca)
        s.pg([P(0,-b*.42),P(L,-b*.42),P(L,b*.58),P(0,b*.58)],'an'); s.ln(P(0,b*.58-t),P(L,b*.58-t),'h')
        for u in(40,100): s.ci(P(u,0),18/2/VS*.9,'fb')
        s.chain([P(0,-b*.42),P(40,-b*.42),P(100,-b*.42)],-8 ,['40','60']); return P
    VS=5; V=vw(60,205,5); a=math.atan(7/5)
    s.rect(V,-90,0,180,620); s.ln(V(0,0),V(0,620),'h'); s.rect(V,-110,-16,220,16,'pl')
    s.pg([V(4,40),V(4,300),V(90,340),V(250,340),V(300,260),V(140,40)],'pl'); P=end(V,60,6,a,480,(99,138.6))
    s.ln(V(0,0),P(560,0),'c'); s.lead(V(4,190),(38,128),'gusset to web','6 mm fillet both','sides, 150 min',a='end'); s.lead(V(272,268),(128,150),'gusset PL 10'); s.lead(P(100,0),(128,162),'2 M16 8.8, holes Ø18'); s.lead(P(420,0),(140,112),'L60×60×6'); s.lead(V(80,-8),(104,206),'base plate, S-06'); s.tx((P(560,0)[0],P(560,0)[1]-3),'brace axis at 54.5° to floor','d')
    s.view((86,228),'Detail 7: wall brace at column foot','1:5')
    V=vw(290,120,5); b=math.atan(5.1/5)
    s.rect(V,-75,-420,150,840); s.ln(V(0,-420),V(0,420),'hd'); s.rect(V,75,-40,380,80,'tu')
    for sg in(1,-1):
        s.pg([V(4,sg*46),V(4,sg*330),V(230,sg*330),V(330,sg*230),V(330,sg*46)],'pl')
    P=end(V,50,5,b,420,(140,142.8)); V2=lambda x,y:V(x,-y); P2=end(V2,50,5,b,420,(140,142.8))
    s.lead(V(-40,300),(262,42),'rafter IPE 300, axis 1 or 2',a='end'); s.lead(V(380,0),(372,137),'strut 160×80×3'); s.lead(V(300,240),(372,92),'gusset PL 10'); s.lead(P(100,0),(372,80),'2 M16 8.8'); s.lead(P(360,0),(389,56),'L50×50×5')
    s.view((300,222),'Detail 8: roof brace node, plan at strut','1:5')
    s.table(196,232,[42,30,42,30,30],[['Brace','Tension','Weakest check','Strength','Ratio'],['Wall L60×60×6','97.7 kN','block shear','103 kN','0.95'],['Roof L50×50×5','63.4 kN','net rupture','73.5 kN','0.86']])
    s.notes(14,244,['Work points: brace axes meet the member axes. Tension-only X: one diagonal works at a time.','Tighten bracing before releasing the crane from the first two frames.','Bolt spacing 60, end distance 40, edge distance along the gauge line of the angle.']); return s.svg()
def s09():
    s=Sheet('S-09','Foundation plan and member schedule','مخطط القواعد وجدول العناصر'); V=vw(62,142,200)
    for i in range(13):
        x=5000*i; br=i in(0,1,11,12); s.ln(V(x,-1500),(V(x,0)[0],V(0,20000)[1]-9),'c'); s.bub((V(x,0)[0],V(0,20000)[1]-12.6),str(i+1))
        for y in(0,20000): B=1800 if br else 1500; s.rect(V,x-B/2,y-1200,B,2400,'cn'); s.rect(V,x-250,y-350,500,700,'sd'); s.tx((V(x,0)[0]+5.2,V(0,y)[1]+(9.5 if y==0 else -7)),'F2' if br else 'F1','t')
    for y,n in zip(range(0,20001,5000),'ABCDE'): s.ln((V(0,0)[0]-12,V(0,y)[1]),V(60000,y),'c'); s.bub((V(0,0)[0]-15.6,V(0,y)[1]),n)
    for x in(0,60000):
        for y in(5000,10000,15000): s.rect(V,x-600,y-600,1200,1200,'cn'); s.rect(V,x-200,y-200,400,400,'sd'); s.tx((V(x,0)[0]+6.5,V(0,y)[1]-2.5),'F3','t')
    s.chain([V(5000*i,-1200) for i in range(13)],-9,['5000']*12); s.chain([V(61200,5000*i) for i in range(5)],-8,['5000']*4); s.view((212,170),'Foundation plan, 26 frame footings and 6 post footings','1:200')
    s.table(14,180,[44,52,56,20],[['Member','Section','Length each','No.'],['Column','IPE 400','7.32 m','26'],['Rafter','IPE 300','≈ 9.98 m','26'],['Haunch','cut from IPE 300','2.50 m','26'],['Roof purlin','RHS 120×60×3 at 1.0 m','5.0 m','264'],['Eave strut','RHS 160×80×3','5.0 m','24'],['Roof strut','RHS 160×80×3','5.0 m','4'],['Wall girt','RHS 150×75×3 at 1.7 m max','5.0 m','132'],['Gable post','IPE 240','7.8 / 8.8 m','6'],['Wall brace','L60×60×6','≈ 8.4 m','8'],['Roof brace','L50×50×5','≈ 6.9 m','16'],['Sag rod line','Ø12','10.2 m','24']])
    s.table(196,180,[44,58,46,40],[['Connection','Bolts','Plate','Welds'],['Knee','10 M20 8.8','PL 170×18×746','8 flange, 6 web'],['Apex','6 M20 8.8','2 PL 170×16×396','8 flange, 6 web'],['Base','4 M20 gr. 4.6, 500 embed','PL 450×220×16','6'],['Purlin cleat','2 M12 8.8','L100×100×8','6'],['Bracing','2 M16 8.8 each end','PL 10','6'],['Fly brace','1 M16 8.8 each end','PL 8','5']])
    s.notes(196,228,['Quantities are for checking, not for ordering. Shop drawings set final lengths.','Paint and corrosion protection to suit the site; seal both ends of every tube.','Changing any section, spacing, plate or bolt needs a new check of the calculation.','Verify on site: soil report, tube mill certificate, gate wind rating.']); return s.svg()
def all_sheets(D,Hd,Da): return [s01(),s02(),s03(),s04(D,Hd),s05(Da),s06(),s07(),s08(),s09()]
CSS='''.sheet{width:100%;height:auto;display:block}.sheet .pp{fill:#fff}.sheet .fr{fill:none;stroke:#111;stroke-width:.6}
.sheet text{stroke:none;font-family:"IBM Plex Sans",Arial,sans-serif;fill:#111;font-size:3px;font-weight:400}.sheet .d{font-size:2.7px;fill:#111}.sheet .th{font-size:3px;font-weight:700}.sheet .vt{font-size:3.9px;font-weight:700}.sheet .no{font-size:9px;font-weight:700}.sheet .g{font-size:3.2px;font-weight:700}.sheet .ar{font-family:"IBM Plex Sans Arabic",Tahoma,sans-serif;font-size:4px;font-weight:600}
.sheet line{fill:none;stroke:#111}.sheet .k{stroke-width:.7}.sheet .m{stroke-width:.35}.sheet .m2{stroke-width:.55;stroke:#8c2b18}.sheet .h{stroke-width:.16;stroke:#333}.sheet .p{stroke-width:.2;stroke:#8c2b18}.sheet .c{stroke-width:.16;stroke:#555;stroke-dasharray:4 1 .8 1}.sheet .hd{stroke-width:.2;stroke-dasharray:1.6 1}.sheet .sr{stroke-width:.25;stroke:#0b5cad;stroke-dasharray:1.4 .8}.sheet .br{stroke-width:.35;stroke:#0b5cad}.sheet .br2{stroke-width:.9;stroke:#0b5cad}.sheet .fl{stroke-width:.6;stroke:#1d7a3a}.sheet .rb{stroke-width:.45;stroke:#8c2b18}
.sheet polygon,.sheet circle{stroke:#111;stroke-width:.3}.sheet .fs{fill:#e4e7ea}.sheet .pl{fill:#f0c9bc;stroke:#8c2b18}.sheet .tu{fill:#fbe3da;stroke:#8c2b18;stroke-width:.25}.sheet .wh{fill:#fff;stroke:#8c2b18;stroke-width:.2}.sheet .an{fill:#cfe1f3;stroke:#0b5cad}.sheet .cn{fill:#ececec;stroke:#666}.sheet .gr{fill:#cfcfcf;stroke:#666}.sheet .fb{fill:#0b5cad;stroke:none}.sheet .sd{fill:#333;stroke:none}.sheet .dot{fill:#111;stroke:none}.sheet .bub{fill:#fff;stroke:#111;stroke-width:.3}'''
if __name__=='__main__':
    import sys; out=sys.argv[1]
    for i,x in enumerate(all_sheets(585.67,274.3,305.94)): open(f'{out}/sh{i+1}.html','w').write(f'<meta charset=utf-8><style>body{{margin:0}}{CSS}</style>{x}')
