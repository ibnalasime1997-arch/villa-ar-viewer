"""Portal frame 20x60 m, eave 7, ridge 9, bay 5 m: loads, 2nd-order analysis, member checks.
Units: kN, m (analysis); N, mm (section checks). M>0 = inner flange in tension."""
import numpy as np, math
E=200e6; G=77.2e6; FY=275.; FU=430.
#      h   b   tw   tf   r   A    Ix     Sx    Zx    ry   Iy    J     Cw       Zy
T={120:(120,64,4.4,6.3,7,13.2,318,53,60.7,1.45,27.7,1.74,890,13.6),
140:(140,73,4.7,6.9,7,16.4,541,77.3,88.3,1.65,44.9,2.45,1980,19.2),
160:(160,82,5.0,7.4,9,20.1,869,109,124,1.84,68.3,3.60,3960,26.1),
180:(180,91,5.3,8.0,9,23.9,1317,146,166,2.05,101,4.79,7430,34.6),
200:(200,100,5.6,8.5,12,28.5,1943,194,221,2.24,142,6.98,12990,44.6),
220:(220,110,5.9,9.2,12,33.4,2772,252,285,2.48,205,9.07,22670,58.1),
240:(240,120,6.2,9.8,15,39.1,3892,324,367,2.69,284,12.9,37390,73.9),
270:(270,135,6.6,10.2,15,45.9,5790,429,484,3.02,420,15.9,70580,97),
300:(300,150,7.1,10.7,15,53.8,8356,557,628,3.35,604,20.1,125900,125),
330:(330,160,7.5,11.5,18,62.6,11770,713,804,3.55,788,28.2,199100,154),
360:(360,170,8.0,12.7,18,72.7,16270,904,1019,3.79,1043,37.3,313600,191),
400:(400,180,8.6,13.5,21,84.5,23130,1156,1307,3.95,1318,51.1,490000,229),
450:(450,190,9.4,14.6,21,98.8,33740,1500,1702,4.12,1676,66.9,791000,276),
500:(500,200,10.2,16.0,21,116,48200,1928,2194,4.31,2142,89.3,1249000,336),
550:(550,210,11.1,17.2,24,134,67120,2441,2787,4.45,2668,123,1884000,401),
600:(600,220,12.0,19.0,24,156,92080,3069,3512,4.66,3387,165,2846000,486)}
class Sec:
    def __init__(s,n):
        s.n=n; s.h,s.b,s.tw,s.tf,s.r,A,Ix,Sx,Zx,ry,Iy,J,Cw,Zy=T[n]
        s.A=A*100;s.Ix=Ix*1e4;s.Sx=Sx*1e3;s.Zx=Zx*1e3;s.ry=ry*10;s.Iy=Iy*1e4;s.J=J*1e4;s.Cw=Cw*1e6;s.Zy=Zy*1e3
        s.rx=math.sqrt(s.Ix/s.A);s.ho=s.h-s.tf;s.rts=math.sqrt(math.sqrt(s.Iy*s.Cw)/s.Sx);s.w=s.A*7850e-9*9.81  # kN/m
        s.Lp=1.76*s.ry*math.sqrt(2e5/FY)
        jc=s.J/(s.Sx*s.ho); s.Lr=1.95*s.rts*2e5/(.7*FY)*math.sqrt(jc+math.sqrt(jc*jc+6.76*(.7*FY/2e5)**2))
    def Mn(s,Lb,Cb=1.):   # AISC F2, kNm, Lb mm
        Mp=FY*s.Zx
        if Lb<=s.Lp: m=Mp
        elif Lb<=s.Lr: m=min(Mp,Cb*(Mp-(Mp-.7*FY*s.Sx)*(Lb-s.Lp)/(s.Lr-s.Lp)))
        else:
            l=Lb/s.rts; F=Cb*math.pi**2*2e5/l**2*math.sqrt(1+.078*s.J/(s.Sx*s.ho)*l*l); m=min(Mp,F*s.Sx)
        return m/1e6
    def Pn(s,Lx,Ly):      # AISC E3 + E7, kN
        sl=max(Lx/s.rx,Ly/s.ry); Fe=math.pi**2*2e5/sl**2
        F=.658**(FY/Fe)*FY if FY/Fe<=2.25 else .877*Fe
        c=s.h-2*s.tf-2*s.r; lam=c/s.tw; lr=1.49*math.sqrt(2e5/FY); Ae=s.A
        if lam>lr*math.sqrt(FY/F):
            Fel=(1.31*lr/lam)**2*FY; be=c*(1-.18*math.sqrt(Fel/F))*math.sqrt(Fel/F); Ae=s.A-(c-be)*s.tw
        return F*Ae/1e3,sl,F
    def Vn(s): return .6*FY*s.h*s.tw/1e3
# ---------------- geometry & basic loads
L,He,Hr,S=20.,7.,9.,5.; f=Hr-He; th=math.atan(f/(L/2)); sl=math.hypot(L/2,f)
V=56.; h=(He+Hr)/2; Kz=lambda z:2.01*(max(z,4.6)/274.32)**(2/9.5); Kd=.85; G_=.85
ELEV=600.; KE=math.exp(-.000119*ELEV)          # ASCE 7-16 Table 26.9-1, Riyadh ground elevation
q=lambda z:.613*Kz(z)*Kd*KE*V*V/1e3
qh=q(h); qe=q(He)
def interp():
    fh=(h/L-.25)/.25; ft=(math.degrees(th)-10)/5; ip=lambda a,b,t:a+(b-a)*t
    tab=lambda lo,hi:ip(ip(*lo,ft),ip(*hi,ft),fh)
    return tab((-.7,-.5),(-.9,-.7)),tab((-.18,0),(-.18,-.18)),tab((-.3,-.5),(-.5,-.5))
CPwA,CPwB,CPl=interp()
DROOF,DCOL,DWALL,LR,LRh=.20,.10,.20,.60,.65; GCPI=.18; CS=.163
def wind(ww,rw,rl,lw,gi,qw=None):  # net pressures (kPa, + = toward surface): windward wall, rafter1, rafter2, leeward wall
    qw=qw or qe; i=gi*qh
    return (G_*qw*ww if ww>0 else G_*qh*ww)-i, G_*qh*rw-i, G_*qh*rl-i, G_*qh*lw-i
WP={'W1':wind(.8,CPwA,CPl,-.5,+GCPI),'W2':wind(.8,CPwA,CPl,-.5,-GCPI),
    'W3':wind(.8,CPwB,CPl,-.5,+GCPI),'W4':wind(.8,CPwB,CPl,-.5,-GCPI),
    'W5':wind(-.7,-.9,-.9,-.7,+GCPI),'W6':wind(-.7,-.18,-.18,-.7,-GCPI)}
class Frame:
    def __init__(s,col,raf,haunch=True,HL=2.5,Hd=None,n=(28,40)):
        s.c,s.r=Sec(col),Sec(raf); s.HL=HL; s.haunch=haunch
        s.Hd=Hd or (s.r.h-s.r.tf-s.r.r)   # extra depth at column face
        nc,nr=n; s.xf=s.c.h/2000
        P=[(0,He*i/nc) for i in range(nc+1)]+[(L/2*i/nr,He+f*i/nr) for i in range(1,nr+1)]
        P+=[(L/2+L/2*i/nr,Hr-f*i/nr) for i in range(1,nr+1)]+[(L,He-He*i/nc) for i in range(1,nc+1)]
        s.P=np.array(P); s.N=len(P); s.m=[0]*nc+[1]*nr+[2]*nr+[3]*nc; s.nc,s.nr=nc,nr
        s.el=[]
        for e in range(s.N-1):
            d=s.P[e+1]-s.P[e]; l=math.hypot(*d); xm=(s.P[e]+s.P[e+1])/2
            if s.m[e] in(0,3): A,I,w=s.c.A,s.c.Ix,s.c.w
            else: A,I,w=s.rsec(min(xm[0],L-xm[0]))
            s.el.append((l,d[0]/l,d[1]/l,A*1e-6,I*1e-12,w*1.1))
    def dep(s,x):  # extra haunch depth (mm) at x from column centreline
        if not s.haunch: return 0
        t=(s.xf+s.HL-x)/s.HL; return max(0,min(1,t))*s.Hd
    def rsec(s,x):
        r=s.r; d=s.dep(x)
        if d<=0: return r.A,r.Ix,r.w
        aw=(max(d-r.tf,0))*r.tw; af=r.b*r.tf   # added web + bottom flange
        yw=-r.h/2-max(d-r.tf,0)/2; yf=-r.h/2-d+r.tf/2
        A=r.A+aw+af; y=(aw*yw+af*yf)/A
        I=r.Ix+r.A*y*y+aw*(yw-y)**2+r.tw*max(d-r.tf,0)**3/12+af*(yf-y)**2
        return A,I,A*7850e-9*9.81
    def hS(s,x):  # elastic modulus min at x (mm3), total depth
        r=s.r; d=s.dep(x); A,I,_=s.rsec(x)
        if d<=0: return r.Sx,r.h,A
        aw=(max(d-r.tf,0))*r.tw; af=r.b*r.tf; y=(aw*(-r.h/2-max(d-r.tf,0)/2)+af*(-r.h/2-d+r.tf/2))/A
        return I/max(r.h/2-y,y+r.h/2+d),r.h+d,A
    # load definitions -> per element (qx,qy) kN per m length, plus nodal
    def case(s,k):
        q=np.zeros((s.N-1,2)); F=np.zeros((s.N,2))
        for e,(l,c,sn,A,I,w) in enumerate(s.el):
            m=s.m[e]
            if k=='D': q[e]=(0,-w-(DROOF if m in(1,2) else DWALL)*S)
            elif k=='C' and m in(1,2): q[e]=(0,-DCOL*S)
            elif k=='LR' and m in(1,2): q[e]=(0,-LR*S*abs(c))
            elif k=='LRU' and m==1: q[e]=(0,-LRh*S*abs(c))
            elif k in WP: p=WP[k][m]*S; q[e]=(p*sn,-p*c)   # inward normal = right-hand side of path
        if k=='E' or k=='N':
            W=s.Wt; 
            if k=='E': F[s.nc,0]=F[s.nc+2*s.nr,0]=CS*W/2
        return q,F
    @property
    def Wt(s): return -sum(s.case('D')[0][e][1]*s.el[e][0]+s.case('C')[0][e][1]*s.el[e][0] for e in range(s.N-1))
    def comb(s,co):
        q=np.zeros((s.N-1,2));F=np.zeros((s.N,2))
        for k,v in co.items():
            if k=='T': continue
            a,b=s.case(k); q+=v*a;F+=v*b
        return q,F
    def solve(s,co,second=True,red=1.,notional=False,fixed=False,rigid=False):
        q,F=s.comb(co); dT=co.get('T',0)*35
        if notional:
            g=-sum(q[e][1]*s.el[e][0] for e in range(s.N-1) for _ in[0]) if True else 0
            qg,_=s.comb({k:v for k,v in co.items() if k in('D','C','LR','LRU')}); Y=-sum(qg[e][1]*s.el[e][0] for e in range(s.N-1))
            F=F.copy(); F[s.nc,0]+=.001*Y; F[s.nc+2*s.nr,0]+=.001*Y
        nd=3*s.N; N=np.zeros(s.N-1)
        for it in range(12 if second else 1):
            K=np.zeros((nd,nd));f_=np.zeros(nd); f_[0::3]+=F[:,0]; f_[1::3]+=F[:,1]; st=[]
            for e,(l,c,sn,A,I,w) in enumerate(s.el):
                EA=E*A*red*(1e4 if rigid else 1);EI=E*I*red
                k=np.zeros((6,6)); a=EA/l;b=12*EI/l**3;d=6*EI/l**2;g=4*EI/l;h_=2*EI/l
                k[0,0]=k[3,3]=a;k[0,3]=k[3,0]=-a
                k[1,1]=k[4,4]=b;k[1,4]=k[4,1]=-b
                for i,j,v in((1,2,d),(1,5,d),(2,4,-d),(4,5,-d)): k[i,j]=k[j,i]=v
                k[2,2]=k[5,5]=g;k[2,5]=k[5,2]=h_
                if second:
                    P=N[e]; kg=np.zeros((6,6)); x=P/(30*l)
                    for i,j,v in((1,1,36),(4,4,36),(1,4,-36),(1,2,3*l),(1,5,3*l),(2,4,-3*l),(4,5,-3*l),(2,2,4*l*l),(5,5,4*l*l),(2,5,-l*l)): kg[i,j]=kg[j,i]=x*v
                    k=k+kg
                R=np.zeros((6,6));R[:2,:2]=R[3:5,3:5]=[[c,sn],[-sn,c]];R[2,2]=R[5,5]=1
                qa=q[e][0]*c+q[e][1]*sn; qt=-q[e][0]*sn+q[e][1]*c
                fe=np.array([qa*l/2,qt*l/2,qt*l*l/12,qa*l/2,qt*l/2,-qt*l*l/12])
                Tn=EA*1.2e-5*dT; fe=fe+np.array([-Tn,0,0,Tn,0,0])
                ix=np.r_[3*e:3*e+6]; K[np.ix_(ix,ix)]+=R.T@k@R; f_[ix]+=R.T@fe; st.append((k,R,fe,ix))
            fx=[0,1,nd-3,nd-2]+([2,nd-1] if fixed else []); fr=np.setdiff1d(np.arange(nd),fx)
            u=np.zeros(nd); u[fr]=np.linalg.solve(K[np.ix_(fr,fr)],f_[fr])
            res=np.array([k@(R@u[ix])-fe for k,R,fe,ix in st]); N2=(res[:,3]-res[:,0])/2
            if np.abs(N2-N).max()<1e-4: break
            N=N2
        r=K@u-f_
        # sagging (inside tension): inside is on right of path -> tension at local -y => M = -res[2] at i
        M=np.r_[-res[:,2],res[-1,5]]; Vv=np.r_[res[:,1],-res[-1,4]]
        return dict(u=u.reshape(-1,3),M=M,N=np.r_[N2,N2[-1]],Ni=np.r_[res[:,0]*-1,res[-1,3]],V=Vv,Rl=(r[0],r[1]),Rr=(r[nd-3],r[nd-2]))
COMB=[('1','1.4D',{'D':1.4,'C':1.4}),('2','1.2D + 0.5Lr',{'D':1.2,'C':1.2,'LR':.5}),
('3a','1.2D + 1.6Lr',{'D':1.2,'C':1.2,'LR':1.6}),('3b','1.2D + 1.6Lr (نصف السقف)',{'D':1.2,'C':1.2,'LRU':1.6}),
('3c','1.2D + 1.6Lr + 0.5W4',{'D':1.2,'C':1.2,'LR':1.6,'W4':.5}),('3d','1.2D + 1.6Lr + 0.5W6',{'D':1.2,'C':1.2,'LR':1.6,'W6':.5})]
COMB+=[(f'4-{k}',f'1.2D + 1.0{k} + 0.5Lr',{'D':1.2,'C':1.2,'LR':.5,k:1.}) for k in WP]
COMB+=[('5','1.2D + 1.0E',{'D':1.2+.2*.49,'C':1.2+.2*.49,'E':1.})]
COMB+=[(f'6-{k}',f'0.9D + 1.0{k}',{'D':.9,k:1.}) for k in WP]
COMB+=[('7','0.9D + 1.0E',{'D':.9-.2*.49,'E':1.}),('8','1.2D + 1.6Lr + 1.0T',{'D':1.2,'C':1.2,'LR':1.6,'T':1.})]
