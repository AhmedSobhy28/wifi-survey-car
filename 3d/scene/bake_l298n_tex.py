import numpy as np
from PIL import Image
C=np.array([24.8322, 43.0-27.0463, 71.0771])
R=np.array([[0.99540992,0.08734420,-0.03911629],
            [0.08629821,-0.99588481,-0.02767796],
            [-0.04137283,0.02417525,-0.99885126]])
Rb=np.array([[R[0][0],-R[1][0],-R[2][0]],
             [R[0][1],-R[1][1],-R[2][1]],
             [R[0][2],-R[1][2],-R[2][2]]])
lens=54.166; sw=36.0
photo=np.asarray(Image.open('/downloads/ref.png').convert('RGB'),dtype=float)
PH,PW=photo.shape[:2]
parts=np.asarray(Image.open('/downloads/parts3.png').convert('L'),dtype=float)<200.0
pm=parts.copy()
for _ in range(3):
    pm = pm | np.roll(pm,1,0) | np.roll(pm,-1,0) | np.roll(pm,1,1) | np.roll(pm,-1,1)
N=1024
half_w=0.5*sw/lens; half_h=half_w*(PH/PW)
xs=(np.arange(N)+0.5)/N*43.0
vs=(np.arange(N)+0.5)/N*43.0
X,V=np.meshgrid(xs,vs)
P=np.stack([X,43.0-V,np.full_like(X,1.6)],axis=-1)
D=(P-C)@Rb
dz=D[...,2]
u=0.5+0.5*(D[...,0]/(-dz))/half_w
v=0.5+0.5*(D[...,1]/(-dz))/half_h
px=u*PW-0.5; py=(1-v)*PH-0.5
inside=(px>=0)&(px<PW-1)&(py>=0)&(py<PH-1)&(dz<0)
ix=np.clip(px,0,PW-1.001); iy=np.clip(py,0,PH-1.001)
x0=ix.astype(int); y0=iy.astype(int); fx=(ix-x0)[...,None]; fy=(iy-y0)[...,None]
s=(photo[y0,x0]*(1-fx)*(1-fy)+photo[y0,x0+1]*fx*(1-fy)+photo[y0+1,x0]*(1-fx)*fy+photo[y0+1,x0+1]*fx*fy)
piy=np.clip(py.astype(int),0,PH-1); pix=np.clip(px.astype(int),0,PW-1)
valid=inside & (~pm[piy,pix])
print('valid fraction %.3f'%valid.mean())
tex=s.copy(); w=valid.astype(float)
for it in range(240):
    acc=tex*w[...,None]; accn=w.copy()
    for sh,ax in ((1,0),(-1,0),(1,1),(-1,1)):
        w2=np.roll(w,sh,ax); t2=np.roll(tex,sh,ax)
        acc+=t2*w2[...,None]; accn+=w2
    fill=(accn>0)
    tex=np.where(valid[...,None], s, np.where(fill[...,None], acc/np.maximum(accn,1e-9)[...,None], tex))
    w=np.where(valid,1.0,np.where(fill,1.0,0.0))
out=np.clip(tex,0,255).astype(np.uint8)
Image.fromarray(out).save('/downloads/board_tex.png')
print('wrote', out.shape)
