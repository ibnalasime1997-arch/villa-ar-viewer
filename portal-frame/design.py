"""Runs every check and returns one dict R used by report.py. Run directly for a text summary."""
from frame import *
from rhs import RHS
PUR=[.1+i for i in range(11)]; FLYR=[1.1,2.1,3.1,6.1,9.1,10.10]; HLEN=2.5; SPP=1.0; PT=(120,60,3)   # roof tube, 1 sag rod line at mid-span
GIRT=[1.7,3.35,5.0,6.6]; FLYC=[0,3.35,6.6]; YC=6.6; BP,GA,PF,TS=170,90,40,15; FNT=620.; FNV=372.
Ab=lambda d:math.pi*d*d/4
def cb(xs,ms,a,b):
    f=lambda t:abs(np.interp(a+t*(b-a),xs,ms)); mx=max(f(t) for t in np.linspace(0,1,41))
    return min(3.,12.5*mx/(2.5*mx+3*f(.25)+4*f(.5)+3*f(.75))) if mx>1e-6 else 1.
def member(sec,xs,M,N,inner,outer,Lx,lo,hi):
    best=dict(r=0); Ly=max(np.diff(inner))*1e3; Pn,slr,Fcr=sec.Pn(Lx*1e3,Ly)
    for x,m,n in zip(xs,M,N):
        if x<lo-1e-6 or x>hi+1e-6: continue
        pts=outer if m>0 else inner           # M>0: outer flange compressed (purlins/girts), else inner flange (fly braces)
        if m>0: pts=outer
        j=max(0,min(len(pts)-2,int(np.searchsorted(pts,x))-1)); a,b=pts[j],pts[j+1]
        C=cb(xs,M,a,b); Mn=sec.Mn((b-a)*1e3,C); phM=.9*Mn
        Pc=.9*Pn if n<0 else .9*FY*sec.A/1e3; p=abs(n)/Pc; mm=abs(m)/phM
        r=p+8/9*mm if p>=.2 else p/2+mm
        if r>best['r']: best=dict(r=r,x=x,M=m,N=n,Lb=b-a,Cb=C,Mn=Mn,phM=phM,Pc=Pc,Pn=Pn,Fcr=Fcr,slr=slr,p=p,m=mm)
    return best
def checks(F,combs=COMB):
    nc,nr=F.nc,F.nr; out=[]; xc=np.linspace(0,He,nc+1); xr=np.linspace(0,sl,nr+1)
    outer=[0]+PUR[1:-1]+[sl]; inner=[0]+FLYR[:-1]+[sl]; up=[0]+GIRT; hxe=(F.xf+F.HL)*sl/(L/2); cs,sn=math.cos(th),math.sin(th)
    for id,name,co in combs:
        A=F.solve(co,red=.8,notional=True); M,V=A['M'],A['V']; el=A['N'][:-1]; sides=[]
        for side in(0,1):
            m=M if side==0 else M[::-1]; n=el if side==0 else el[::-1]; v=np.abs(V[:-1] if side==0 else V[::-1][:-1])
            nr_=np.r_[n[nc:nc+nr],n[nc+nr-1]]; mr=m[nc:nc+nr+1]
            c=member(F.c,xc,m[:nc+1],np.r_[n[:nc],n[nc-1]],FLYC,up,He,0,YC); r=member(F.r,xr,mr,nr_,inner,outer,2*sl,hxe,sl); hb=dict(r=0)
            for i in range(nr+1):
                x=xr[i]*cs
                if F.xf-1e-9<=x<=F.xf+F.HL:
                    Sx,d,Ar=F.hS(x); z=abs(mr[i])*1e6/(.9*FY*Sx)+abs(nr_[i])*1e3/(.9*FY*Ar)
                    if z>hb['r']: hb=dict(r=z,x=x,M=mr[i],N=nr_[i],S=Sx,d=d,A=Ar)
            sides.append(dict(col=c,raf=r,hau=hb,Mk=m[nc],Mf=np.interp(F.xf/cs,xr,mr),Nk=n[nc],Vk=v[nc]*cs+abs(n[nc])*sn,Vc=v[:nc].max(),Vr=v[nc:nc+nr].max(),
              base=A['Rl'] if side==0 else (-A['Rr'][0],A['Rr'][1])))
        out.append(dict(id=id,name=name,s=sides,Ma=M[nc+nr],Na=el[nc+nr],M=M,Mmid=(M[nc+9:F.N-1-nc-8].max(),M[nc+9:F.N-1-nc-8].min())))
    return out
def gov(ch,k): return max(((s[k],c['id'],i) for c in ch for i,s in enumerate(c['s'])),key=lambda t:t[0]['r'])
def flex(F0,k):
    """independent check: force method, prismatic, inextensible. Redundant X = inward thrust at right base."""
    q_,FF=F0.comb({k:1.}); P=F0.P; n=F0.N; ln=[F0.el[e][0] for e in range(n-1)]
    mid=[(P[e]+P[e+1])/2 for e in range(n-1)]
    Fx=sum(q_[e][0]*ln[e] for e in range(n-1))+FF[:,0].sum(); Fy=sum(q_[e][1]*ln[e] for e in range(n-1))
    Mo=sum((mid[e][0]*q_[e][1]-mid[e][1]*q_[e][0])*ln[e] for e in range(n-1))-sum(P[i][1]*FF[i,0] for i in range(n))
    Vr=-Mo/L; Vl=-Fy-Vr; Hl=-Fx; num=den=0
    for e in range(n-1):
        p=mid[e]; m=Vl*p[0]-Hl*p[1]
        for j in range(e): m+=q_[j][1]*ln[j]*(p[0]-mid[j][0])-q_[j][0]*ln[j]*(p[1]-mid[j][1])
        c=(P[e]+p)/2; m+=q_[e][1]*ln[e]/2*(p[0]-c[0])-q_[e][0]*ln[e]/2*(p[1]-c[1])
        for i in range(e+1): m-=FF[i,0]*(p[1]-P[i][1])
        I=F0.el[e][4]; num+=m*p[1]*ln[e]/I; den+=p[1]**2*ln[e]/I
    X=num/den; return Hl+X,Vl,-X,Vr
# ---------------- connections -----------------
def yl4E(bp,g,pfi,pfo,h0,h1): s=.5*math.sqrt(bp*g); return bp/2*(h1*(1/pfi+1/s)+h0/pfo-.5)+2/g*h1*(pfi+s),s
def ylcf(bf,g,psi,pso,h0,h1): s=.5*math.sqrt(bf*g); return bf/2*(h1*(1/s+1/psi)+h0*(1/s+1/pso))+2/g*(h1*(s+psi)+h0*(s+pso)),s
def knee(F,Mu,Nt=0,d=20,tp=18,bp=BP,g=GA,pf=PF):
    r,c=F.r,F.c; cs=math.cos(th); D=(r.h+F.Hd)/cs; tf=r.tf/cs; o=dict(D=D,tfb=tf,Nt=Nt)
    Mu=Mu+max(Nt,0)*(D-tf)/2e3; o['Mu']=Mu                      # axial tension converted to extra flange couple (conservative)
    o['h0']=D+pf-tf/2; o['h1']=D-1.5*tf-pf; o['Pt']=.75*FNT*Ab(d)/1e3
    o['phMnp']=2*o['Pt']*(o['h0']+o['h1'])/1e3; o['Tb']=Mu*1e3/(2*(o['h0']+o['h1']))
    o['Yp'],o['s']=yl4E(bp,g,pf,pf,o['h0'],o['h1']); o['tpreq']=math.sqrt(1.11*Mu*1e6/(.9*FY*o['Yp']))
    ts=TS; ps=(2*pf+tf-ts)/2; o['ps']=ps; o['Yc'],o['sc']=ylcf(c.b,g,ps,ps,o['h0'],o['h1']); o['tfreq']=math.sqrt(1.11*Mu*1e6/(.9*FY*o['Yc']))
    o['Ff']=Mu*1e3/(D-tf); kc=c.tf+c.r; o['kc']=kc; hh=c.h-2*kc; o['hh']=hh
    o['Rwy']=(3*kc+tf+2*tp)*FY*c.tw/1e3; o['Rwb']=.5*.9*24*c.tw**3*math.sqrt(2e5*FY)/hh/1e3; o['Rfb']=.5*.9*6.25*c.tf**2*FY/1e3  # halved: top force is near the column end (J10)
    o['Rst']=.9*FY*2*55*ts/1e3; o['Fst']=o['Ff']-min(o['Rwy'],o['Rwb'],o['Rfb']); o['Vpz']=.9*.6*FY*c.h*c.tw/1e3; o['rv']=.75*FNV*Ab(d)/1e3
    c3=2*pf+tf; s_=o['sc']; Yu=c.b/2*(o['h0']+o['h1'])/s_+2/g*(o['h1']*(s_+.75*c3)+o['h0']*(s_+.25*c3)+c3*c3/2)+g/2; o['Yu']=Yu; o['tfu']=math.sqrt(1.11*Mu*1e6/(.9*FY*Yu))   # unstiffened flange
    lw=r.b+(r.b-r.tw-2*r.r); o['Lw']=lw; o['Rw']=.75*.6*482*1.5*.707*8*lw/1e3; o['Ffull']=.9*FY*r.b*r.tf/1e3
    return o
def run(c=400,r=300):
    F=Frame(c,r,HL=HLEN); ch=checks(F); R=dict(F=F,ch=ch); R['gc'],R['gr'],R['gh']=(gov(ch,k) for k in('col','raf','hau'))
    K=[(s['Mf'],x['id'],s) for x in ch for s in x['s']]; R['kc']=min(K,key=lambda t:t[0]); R['ko']=max(K,key=lambda t:t[0])
    R['knee']=knee(F,abs(R['kc'][0]),R['kc'][2]['Nk']); R['kneeo']=knee(F,R['ko'][0],R['ko'][2]['Nk'])
    for k in('Vk','Vc','Vr'): R[k]=max(s[k] for x in ch for s in x['s'])
    R['Map']=max((x['Ma'],x['id'],x['Na']) for x in ch); R['Man']=min((x['Ma'],x['id'],x['Na']) for x in ch)
    s=F.r; D=s.h/math.cos(th); tf=s.tf/math.cos(th); pf=PF; Pt=R['knee']['Pt']; a=dict(D=D,h0=D+pf-tf/2,h1=D-1.5*tf-pf)
    M=R['Map'][0]+max(R['Map'][2],0)*(D-tf)/2e3; Mn=abs(R['Man'][0])+max(R['Man'][2],0)*(D-tf)/2e3; a['M']=M;a['Mn']=Mn
    a['phMnp']=2*Pt*(a['h0']+a['h1'])/1e3; a['Y'],a['s']=yl4E(BP,GA,pf,pf,a['h0'],a['h1']); a['tp']=math.sqrt(1.11*M*1e6/(.9*FY*a['Y']))
    a['phf']=2*Pt*a['h1']/1e3; a['Yf']=BP/2*a['h1']*(1/pf+1/a['s'])+2/GA*a['h1']*(pf+a['s']); a['tpf']=math.sqrt(1.11*Mn*1e6/(.9*FY*a['Yf'])); a['Ff']=M*1e3/(D-tf); R['apex']=a
    sv={}; nc,nr=F.nc,F.nr; m2=F.N-1
    for fac in(.44,.6): sv[fac]={k:max(abs(F.solve({'D':1,k:fac})['u'][[nc,m2-nc],0]))*1e3 for k in('W1','W2','W3','W4')}
    sv['Lr']=-F.solve({'LR':1})['u'][nc+nr,1]*1e3; sv['DL']=-F.solve({'D':1,'C':1,'LR':1})['u'][nc+nr,1]*1e3; R['sv']=sv
    g={'D':1.2,'C':1.2,'LR':1.6}; d=lambda z:F.solve({**g,'E':1},second=z,red=.8)['u'][nc,0]-F.solve(g,second=z,red=.8)['u'][nc,0]; R['B2']=d(True)/d(False)
    R['uc']={}
    for k in('D','C','LR','LRU',*WP,'E','T'):
        A=F.solve({k:1},second=False); M=A['M']; R['uc'][k]=dict(Rl=A['Rl'],Rr=A['Rr'],Mk=(M[nc],M[m2-nc]),Ma=M[nc+nr],M=M)
    P=Frame(c,r,haunch=False); R['vf']={}
    for k in('D','LR',*WP,'E'):
        a=P.solve({k:1},second=False,rigid=True); R['vf'][k]=(a['Rl'][0],a['Rl'][1],a['Rr'][0],a['Rr'][1],a['M'][nc],a['M'][m2-nc],a['M'][nc+nr]),flex(P,k)
    k_=P.r.Ix/P.c.Ix*He/sl; ph=f/He; m=1+ph; B=2*(k_+1)+m; C=1+2*m; N=B+m*C; w=LR*S; Mb=-w*L*L*(3+5*m)/(16*N)
    R['kl']=dict(k=k_,phi=ph,m=m,B=B,C=C,N=N,Mb=Mb,H=-Mb/He,Mc=w*L*L/8+m*Mb)
    b=[(x['id'],)+tuple(s['base']) for x in ch for s in x['s']]; R['bases']=b
    R['bmax']=max(b,key=lambda t:t[2]); R['bmin']=min(b,key=lambda t:t[2]); R['hmax']=max(b,key=lambda t:abs(t[1])); R['buh']=max((t for t in b if t[2]<0),key=lambda t:abs(t[1]))
    old=dict(WP); ex=dict(W1=(.8,CPwA,CPl,-.5,1),W2=(.8,CPwA,CPl,-.5,-1),W3=(.8,CPwB,CPl,-.5,1),W4=(.8,CPwB,CPl,-.5,-1),W5=(-.7,-.9,-.9,-.7,1),W6=(-.7,-.18,-.18,-.7,-1))
    for k,v in ex.items(): WP[k]=wind(*v[:4],v[4]*.55)
    c2=checks(F); WP.update(old); R['pe']={k:(gov(c2,k)[0]['r'],gov(c2,k)[1]) for k in('col','raf','hau')}; R['peN']=min(s['base'][1] for x in c2 for s in x['s'])
    R['peK']=max(abs(s['Mf']) for x in c2 for s in x['s'])
    R['sec']=secondary(R); R['fd']=found(R); return R
# ASCE 7-16 Fig. 30.3-2B, gable 7 < theta <= 20: (GCp1, A1 ft2, GCp2, A2 ft2). 1 = zones 1 and 2e; 2 = 2n, 2r, 3e; 3 = 3r
ROOF={1:(-2.0,20,-.5,100),2:(-3.0,10,-1.0,250),3:(-3.6,10,-1.8,100),'p':(.7,2,.3,100)}
def glog(a,v1,A1,v2,A2): t=min(1,max(0,math.log(a*10.764/A1)/math.log(A2/A1))); return v1+(v2-v1)*t
def gcp(a,v1,v2,A2): t=min(1,max(0,math.log10(max(a*10.764,10)/10)/math.log10(A2/10))); return v1+(v2-v1)*t
def lump(F,co):
    """Same loads, but delivered to the frame only as purlin / girt reactions (point loads). Self weight stays distributed."""
    q_,FF=F.comb(co); FF=FF.copy(); nc,nr=F.nc,F.nr; dk=co.get('D',0); st=[0,nc,nc+nr,nc+2*nr,F.N-1]; Q=q_.copy()
    for m in range(4):
        a,b=st[m],st[m+1]; pos=[]; t=0; ln=[F.el[e][0] for e in range(a,b)]; tot=sum(ln); nodes=np.r_[0,np.cumsum(ln)]
        pts=PUR if m in(1,2) else [0]+GIRT+[He]
        if m in(2,3): pts=[tot-x for x in pts][::-1]
        G=np.zeros((len(pts),2))
        for k,e in enumerate(range(a,b)):
            w=q_[e]-np.array([0,-dk*F.el[e][5]]); Q[e]=q_[e]-w; x=(nodes[k]+nodes[k+1])/2
            i=max(0,min(len(pts)-2,int(np.searchsorted(pts,x))-1)); z=(x-pts[i])/(pts[i+1]-pts[i]); G[i]+=w*ln[k]*(1-z); G[i+1]+=w*ln[k]*z
        for x,g in zip(pts,G):
            i=max(0,min(len(ln)-1,int(np.searchsorted(nodes,x))-1)); z=(x-nodes[i])/ln[i]; FF[a+i]+=g*(1-z); FF[a+i+1]+=g*z
        if m==1: G1=G
    P=Frame(F.c.n,F.r.n,HL=F.HL); P.comb=lambda _: (Q,FF); return P,G1
def secondary(R):
    F=R['F']; o={}; p=RHS(*PT); ps=RHS(160,80,3); sp=SPP; Ae=S*max(sp,S/3); z={i:glog(Ae,*v) for i,v in ROOF.items()}
    c,s=math.cos(th),math.sin(th); wd=.20*sp; wc=.10*sp; wl=1.0*sp*c; wu=1.2*(wd+wc)+1.6*wl; wn,wt=wu*c,wu*s
    Mx,My=wn*S*S/8,wt*S*S/32; pu=qh*(abs(z[3])+.18); wup=pu*sp-.9*wd*c; p2=qh*(abs(z[2])+.18); w2u=p2*sp-.9*wd*c; Ra=(wup*2*4+w2u*3*1.5)/S; x0=2+(Ra-wup*2)/w2u; Mup=Ra*x0-wup*2*(x0-1)-w2u*(x0-2)**2/2; Mt=.9*wd*s*S*S/32
    phu=p.ltb(2500,1.14); pp=max(.77,qh*(z['p']+.18)); w3=1.2*(wd+wc)*c+1.6*wl*c+.5*pp*sp; M3=w3*S*S/8
    o['pur']=dict(z=z,Ae=Ae,sp=sp,wd=wd,wc=wc,wl=wl,wu=wu,wn=wn,wt=wt,Mx=Mx,My=My,phx=p.phx,phy=p.phy,r1=Mx/p.phx+My/p.phy,pu=pu,wup=wup,p2=p2,w2u=w2u,Ra=Ra,x0=x0,Mup=Mup,phu=phu,Mt=Mt,r2=Mup/phu+Mt/p.phy,pp=pp,w3=w3,M3=M3,r3=M3/p.phx+My/p.phy,
        Ts=(1.2*.3+1.6*c)*s*sl*S*5/8,phTs=.75*.75*400*Ab(12)/1e3,dl=5*wl*c*S**4*1e12/(384*2e5*p.Ix),V=Ra+w2u*S/2,phV=p.phV,s=p,Mc=wt*S*.08,phc=.9*FY*100*64/4/1e6,bb=2*.75*2.4*12*p.td*FU/1e3,bv=.75*FNV*Ab(12)/1e3)
    g=RHS(150,75,3); sg=1.7; z4,z5,zp=gcp(Ae,-1.1,-.8,500),gcp(Ae,-1.4,-.8,500),gcp(Ae,1.0,.7,500); pw=qh*(abs(z5)+.18); w=pw*sg; M=w*S*S/8; My=1.2*.2*sg*S*S/8; ph=g.ltb(5000,1.14)
    o['girt']=dict(z4=z4,z5=z5,zp=zp,sp=sg,p=pw,w=w,M=M,wy=1.2*.2*sg,My=My,ph=ph,phy=g.phy,r=M/ph+My/g.phy,d=5*.44*w*S**4*1e12/(384*2e5*g.Ix),dy=5*.2*sg*S**4*1e12/(384*2e5*g.Iy),s=g)
    gp=Sec(240); H=9.; zz=gcp(H*S,-1.1,-.8,500); pg=q(9)*(abs(zz)+.18); w=pg*S; M=w*H*H/8; phm=.9*gp.Mn(1700,1.0); Pu=1.2*(.2*S*H+gp.w*H); Pn=gp.Pn(9000,1700)[0]
    o['post']=dict(gc=zz,p=pg,w=w,M=M,ph=phm,Pu=Pu,phPn=.9*Pn,r=Pu/(.9*Pn)/2+M/phm,d=5*.44*w*H**4*1e12/(384*2e5*gp.Ix),V=w*H/2)
    q9=q(9); pl=G_*q9*.8+G_*qh*.25; P1,P2,P0=pl*S*8/2,pl*S*9/2,pl*2.5*7/2; Vr=P1+P2/2; Ld=math.hypot(5,5/c); Fd=Vr*Ld/5; Fw=Vr+P0; Lw=math.hypot(5,He); Tw=Fw*Lw/5
    def ang(b,t,A,rx,T,L_):   # single angle, 2 M16 in one leg, e=40, pitch=60
        y=.9*FY*A/1e3; Ae_=(A-20*t)*.6; u=.75*FU*Ae_/1e3; gv=100*t; nv=gv-1.5*20*t; nt=(b-35*b/60-10)*t; bs=.75*(min(.6*FU*nv,.6*FY*gv)+FU*nt)/1e3; bl=2*.75*FNV*Ab(16)/1e3; br=2*.75*2.4*16*t*FU/1e3
        m=min(y,u,bs,bl,br); return dict(b=b,t=t,A=A,y=y,Ae=Ae_,u=u,gv=gv,nv=nv,nt=nt,bs=bs,bl=bl,br=br,m=m,r=T/m,sl=L_/2*1e3/rx,rx=rx)
    lam=5000/ps.ry; Fe=math.pi**2*2e5/lam**2; Fcr=.658**(FY/Fe)*FY if FY/Fe<=2.25 else .877*Fe; Pt=.9*Fcr*ps.A/1e3
    we=p2*.5-.9*.2*.5*c; Me=we*S*S/8; phs=ps.ltb(5000,1.14); a=Vr/Pt; rs=a+8/9*Me/phs if a>=.2 else a/2+Me/phs
    lr=5000/p.ry; Pr=.9*.877*math.pi**2*2e5/lr**2*p.A/1e3; a=P2/2/Pr; Mr=(abs(WP['W5'][1])*sp-.9*wd*c)*S*S/8; rr=a+8/9*Mr/p.phx if a>=.2 else a/2+Mr/p.phx   # ridge: two tubes share P2
    wh=pw*.2; Mh=wh*S*S/8; ae=Fw/Pt; re_=ae+8/9*Mh/ps.phy if ae>=.2 else ae/2+Mh/ps.phy
    Nt=(Vr*10-P1*5)/5; vb=Fw*He/S; rb=0
    for x in R['ch']:
        if x['id'][-2:] not in('W5','W6'): continue
        for d_ in x['s']: rb=max(rb,d_['raf']['r']+Nt/(.9*F.r.Pn(2*sl*1e3,3000)[0]))
        rbc=max(d_['col']['r'] for d_ in x['s'])+vb/(.9*F.c.Pn(7000,3350)[0]); o['rbc']=max(o.get('rbc',0),rbc)
    o['br']=dict(p=pl,q9=q9,P1=P1,P2=P2,P0=P0,Vr=Vr,Ld=Ld,Fd=Fd,Fw=Fw,Lw=Lw,Tw=Tw,w=ang(60,6,691,18.2,Tw,Lw),f=ang(50,5,480,15.1,Fd,Ld),Eq=CS*13*F.Wt/4,es=dict(P=Pt,sl=lam,M=Mh,ph=ps.phy,r=re_),st=dict(P=Pt,sl=lam,Fcr=Fcr,w=we,M=Me,ph=phs,r=rs,s=ps),rd=dict(sl=lr,P=Pr,r=rr,M=Mr),up=Fw/2*He/S,Nt=Nt,vb=vb,rraf=rb)
    o['fly']=max(.02*abs(R[k][0]['M'])*1e3/sec.ho for k,sec in(('gr',F.r),('gc',F.c)))
    o['lump']={}
    for i in('3c','4-W4','6-W1'):
        co=[c_ for a_,_,c_ in COMB if a_==i][0]; P,G=lump(F,co); a_=F.solve(co,red=.8)['M']; b=P.solve(co,red=.8)['M']; n=F.nc; e=F.N-1-n; he=n+int(np.argmin(abs(F.P[n:n+F.nr,0]-2.7))); k=lambda M:(M[n],M[e],M[n+F.nr],M[he],M[F.N-1-he]); o['lump'][i]=(k(a_),k(b),G)
    o['G']={k:lump(F,{k:1})[1] for k in('D','C','LR','W1','W4','W5')}; return o
def found(R):
    o={}; fc=25.; B,N_=220,450; o['fp']=R['bmax'][2]*1e3/(B*N_); o['phb']=.65*.85*fc; o['m'],o['n'],o['lam']=(N_-.95*400)/2,(B-.8*180)/2,math.sqrt(400*180)/4; l=max(o['m'],o['n'],o['lam']); o['l']=l; o['t1']=l*math.sqrt(2*o['fp']/(.9*FY))
    T=-R['bmin'][2]; e=(120-8.6)/2; o['T'],o['e']=T,e; tt=lambda T:math.sqrt(4*(T/4*1e3)*e/(.9*FY*2*e)); o['t2']=tt(T); o['Tb']=T+R['sec']['br']['up']; o['t3']=tt(o['Tb'])
    o['phNs']=.75*400*245/1e3; o['phVs']=.65*.6*400*245*.8/1e3
    hef=250/1.5; Nb=10*math.sqrt(fc)*hef**1.5/1e3; psi=.7+.3*190/250; o.update(hef=hef,Nb=Nb,psi=psi,ANo=9*hef**2,AN=350000,phNcb=.70*min(4,350000/(9*hef**2))*psi*Nb)
    o['H']=abs(R['hmax'][1]); o['inter']=max(max(-t[2],0)/4/o['phNs']+abs(t[1])/4/o['phVs'] for t in R['bases']); bu=R['sec']['br']['up']; o['interb']=(o['Tb'])/4/o['phNs']+o['H']/4/o['phVs']
    o['hair']=.75*420*4*78.5/1e3; o['bars']=.9*420*8*201/1e3
    uc=R['uc']; sv=lambda co:[(sum(v*uc[k]['Rl'][0] for k,v in co.items()),sum(v*uc[k]['Rl'][1] for k,v in co.items())),(sum(v*uc[k]['Rr'][0] for k,v in co.items()),sum(v*uc[k]['Rr'][1] for k,v in co.items()))]
    DC={'D':1,'C':1}; A1=[('D+Lr',{**DC,'LR':1})]+[(f'D+0.6{k}',{**DC,k:.6}) for k in WP]+[(f'D+0.75Lr+0.45{k}',{**DC,'LR':.75,k:.45}) for k in WP]; A2=[(f'0.6D+0.6{k}',{'D':.6,k:.6}) for k in WP]
    for tag,LL,BB,ex in(('F1',2.4,1.5,0),('F2',2.4,1.8,.6*bu)):
        w=LL*BB*.4*24+.7*.5*.85*24+(LL*BB-.35)*.8*18; best=dict(q=0); up=dict(fs=99)
        for nm,co in A1:
            for H,V_ in sv(co):
                P=V_+w+(ex if nm[-2:] in('W5','W6') else 0); M=abs(H)*1.25; ec=M/P; qm=P/(LL*BB)*(1+6*ec/LL) if ec<=LL/6 else 2*P/(3*BB*(LL/2-ec))
                if qm>best['q']: best=dict(q=qm,nm=nm,H=abs(H),V=V_,e=ec,P=P)
        for nm,co in A2:
            for H,V_ in sv(co):
                u=V_-(ex if nm[-2:] in('W5','W6') else 0); Ms=(.6*w+max(u,0))*LL/2; Mo=abs(H)*1.25+max(-u,0)*LL/2; r=Ms/Mo
                if r<up['fs']: up=dict(fs=r,nm=nm,H=abs(H),U=-u,Ms=Ms,Mo=Mo)
        o[tag]=dict(L=LL,B=BB,w=w,q=best,up=up)
    o['slide']=max(abs(.6*(uc[k]['Rl'][0]+uc[k]['Rr'][0])) for k in WP); o['slab']=.6*.4*(20*5*.15*24); return o
if __name__=='__main__':
    R=run(); ff=lambda d:{a:(round(float(b),3) if not isinstance(b,(dict,tuple,str)) else b) for a,b in d.items()}
    for k in('gc','gr','gh'): print(k,ff(R[k][0]),R[k][1:])
    for c in R['ch']: print(c['id'],*[[round(float(s[k]['r']),2) for s in c['s']] for k in('col','raf','hau')])
    for k in('knee','kneeo','apex','sv','B2','pe','peN','peK','Map','Man','bmax','bmin','hmax','Vk','Vc','Vr'): print(k,R[k])
    for d in('sec','fd'):
        for k,v in R[d].items(): print(d,k,v)
