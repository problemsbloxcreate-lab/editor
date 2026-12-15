"""Voxel em numpy/OpenCV: item do jogo e moldura de slot como objeto 3D de cubinhos. Sem Blender.
cel = {(x,y): (b,g,r)}  y para cima. Desenha faces com luz, quina clara/escura e obturador feito fora (media de subquadros)."""
import math,cv2,numpy as np
import vanilla as V
def R(rx=0,ry=0,rz=0):
    a,b,c=map(math.radians,(rx,ry,rz)); ca,sa,cb,sb,cc,sc=math.cos(a),math.sin(a),math.cos(b),math.sin(b),math.cos(c),math.sin(c)
    return np.array([[cc,-sc,0],[sc,cc,0],[0,0,1.]])@np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]])@np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]])
_T={}
def tex(nome):
    if nome not in _T:
        im=cv2.imread(V.textura(nome),-1)
        if im.ndim==2: im=cv2.cvtColor(im,cv2.COLOR_GRAY2BGRA)
        if im.shape[2]==3: im=cv2.cvtColor(im,cv2.COLOR_BGR2BGRA)
        _T[nome]=im[:im.shape[1]]
    return _T[nome]
def item(nome):
    """textura -> celulas centradas"""
    im=tex(nome); h,w=im.shape[:2]; c={(x,h-1-y):tuple(int(v) for v in im[y,x,:3]) for y in range(h) for x in range(w) if im[y,x,3]>25}
    xs=[k[0] for k in c]; ys=[k[1] for k in c]; mx,my=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
    return {(x-mx,y-my):v for (x,y),v in c.items()}
def anel(bloco,n=24,e=2,tom=1.,recorte=(0,0)):
    """moldura n x n com e celulas de espessura, na textura do bloco, cantos comidos como no jogo"""
    im=tex(bloco); H,W=im.shape[:2]; c={}
    for x in range(n):
        for y in range(n):
            if min(x,y,n-1-x,n-1-y)>=e: continue
            if (x in(0,n-1)) and (y in(0,n-1)): continue
            p=im[(n-1-y+recorte[1])%H,(x+recorte[0])%W,:3]; c[(x-(n-1)/2,y-(n-1)/2)]=tuple(min(255,int(v*tom)) for v in p)
    return c
ordem_anel=lambda k: (math.atan2(k[0],k[1])/(2*math.pi))%1.      # 0 no topo, sentido horario
# cubo: faces (normal, 4 cantos, vizinho)
F=[((0,0,1),[(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],None),((0,0,-1),[(1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)],None),((1,0,0),[(1,-1,1),(1,-1,-1),(1,1,-1),(1,1,1)],(1,0)),((-1,0,0),[(-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1)],(-1,0)),((0,1,0),[(-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1)],(0,1)),((0,-1,0),[(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1)],(0,-1))]
NF=np.array([f[0] for f in F],float); CF=np.array([f[1] for f in F],float)*.5
L1=np.array([-.42,.66,.62]); L1/=np.linalg.norm(L1); L2=np.array([.75,-.15,.35]); L2/=np.linalg.norm(L2); HV=(L1+np.array([0,0,1.])); HV/=np.linalg.norm(HV)
def faces(cel,rot,pos=(0,0,0),esc=1.,prof=1.6,voa=None,gloss=None,tom=(1.,1.,1.),quina=.11,junto=True):
    """devolve lista (profundidade, pts 3d (4,3), cor bgr). voa: f(k)->(desloc(3), Rlocal, escala) para cubos soltos. gloss: posicao -1..1 de uma faixa de brilho"""
    out=[]; pos=np.asarray(pos,float); esc3=np.array([1,1,prof])
    N=NF@rot.T
    for (x,y),c in cel.items():
        base=np.array([x,y,0.]); Rl=None; s=1.
        if voa:
            q=voa((x,y))
            if q is None: continue
            d,Rl,s=q
            if s<=.02: continue
            base=base+d
        Nn=N if Rl is None else NF@Rl.T@rot.T
        col=np.array(c,float)
        for i in range(6):
            viz=F[i][2]
            if junto and not (voa and (s!=1. or Rl is not None or np.any(d))) and viz and (x+viz[0],y+viz[1]) in cel: continue
            if Nn[i,2]<=-.15: continue
            n=Nn[i]; lam=.50+.46*max(0,n@L1)+.16*max(0,n@L2)+.10*max(0,n[1]); sp=max(0,n@HV)**26*.16
            g=0.
            if gloss is not None and i==0: u=(x+y*.55)/14; g=.62*math.exp(-((u-gloss)/.13)**2)
            cor=np.clip(col*lam*tom+255*(sp+g)*(.35+.65*col/255),0,255)
            P=CF[i]*esc3*s
            if Rl is not None: P=P@Rl.T
            P=((P+base)*esc)@rot.T+pos
            out.append((P[:,2].mean()+(.02 if i==0 else 0),P,cor))
            if quina and i==0 and s>.5:          # quina: luz em cima/esquerda, sombra embaixo/direita
                a,b,c2,d2=P; q=quina; ce=P.mean(0); ins=ce+(P-ce)*(1-2*q)
                for (p0,p1,i0,i1),m in (((d2,c2,3,2),1.17),((a,d2,0,3),1.09),((a,b,0,1),.80),((b,c2,1,2),.88)):
                    out.append((P[:,2].mean()+.03,np.array([p0,p1,ins[i1],ins[i0]]),np.clip(cor*m+(8 if m>1 else 0),0,255)))
    return out
def bloco(texs,rot,pos,esc,brilho=1.):
    """cubo inteiro 16x16 por face com textura: texs=(lado, topo). esc = lado do cubo em unidades"""
    out=[]; N=NF@rot.T
    for i in (0,1,2,3,4,5):
        if N[i,2]<=-.1: continue
        im=tex(texs[1] if i==4 else texs[0]); n=N[i]; lam=(.46+.50*max(0,n@L1)+.16*max(0,n@L2)+.14*max(0,n[1]))*brilho; a,b,c,d=CF[i]*esc
        for yy in range(16):
            for xx in range(16):
                p=im[yy*im.shape[0]//16,xx*im.shape[1]//16]
                if p[3]<26: continue
                u0,u1,v0,v1=xx/16,(xx+1.04)/16,1-(yy+1.04)/16,1-yy/16; f=lambda u,v:a*(1-u)*(1-v)+b*u*(1-v)+c*u*v+d*(1-u)*v
                P=np.array([f(u0,v0),f(u1,v0),f(u1,v1),f(u0,v1)])@rot.T+np.asarray(pos,float); out.append((P[:,2].mean(),P,np.clip(p[:3].astype(float)*lam,0,255)))
    return out
def desenha(L,w,h,px,ss=3,dist=70.,centro=None):
    """lista de faces -> sprite BGRA premultiplicado float32 (h,w). px = pixels por celula no plano z=0"""
    im=np.zeros((h*ss,w*ss,4),np.uint8); cx,cy=(centro or (w/2,h/2)); L=sorted(L,key=lambda q:q[0])
    if L:
        P=np.array([q[1] for q in L]); k=dist/(dist-P[...,2]); X=(cx+P[...,0]*k*px)*ss; Y=(cy-P[...,1]*k*px)*ss; Q=np.round(np.stack([X,Y],-1)*8).astype(np.int32)
        for q,(z,_,c) in zip(Q,L):
            ar=(q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(q[1,1]-q[0,1])
            if abs(ar)<1: continue
            cv2.fillConvexPoly(im,q,(int(c[0]),int(c[1]),int(c[2]),255),cv2.LINE_8,3)
    return cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255
if __name__=='__main__':
    import time
    C=[]
    for k,(bl,it) in enumerate((('block/oak_planks','item/wooden_pickaxe'),('block/cobblestone','item/stone_pickaxe'),('block/iron_block','item/iron_ingot'),('block/gold_block','item/golden_sword'),('block/nether_bricks','item/blaze_rod'),('block/end_stone','item/ender_eye'))):
        t0=time.time(); r=R(10,-24+10*k,0); L=faces(anel(bl),r,prof=3.); L+=faces(item(it),R(8,-10+14*k,0),pos=(0,0,5),esc=1.05,prof=1.8,gloss=-.6+.25*k); im=desenha(L,440,440,13); print(len(L),round((time.time()-t0)*1000),'ms')
        C.append((im[...,:3]+(1-im[...,3:])*np.array([.24,.5,.3]))*255)
    cv2.imwrite('D:/Pobrs/ss/v5/sh/vox.jpg',np.vstack([np.hstack(C[:3]),np.hstack(C[3:])]).clip(0,255).astype(np.uint8))
