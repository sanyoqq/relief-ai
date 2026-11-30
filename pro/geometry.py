"""Relief AI Pro: local height field and closed CNC mesh."""
import numpy as np
from PIL import Image
import io, struct

def normalize(d):
    d=np.asarray(d,dtype=np.float32)
    if d.ndim!=2 or not np.isfinite(d).all(): raise ValueError("Invalid depth")
    lo,hi=np.percentile(d,[1,99])
    if hi-lo<1e-8: raise ValueError("Flat depth")
    return np.clip((d-lo)/(hi-lo),0,1).astype(np.float32)

def png16(d):
    out=io.BytesIO()
    Image.fromarray(np.rint(np.clip(d,0,1)*65535).astype(np.uint16)).save(out,format="PNG")
    return out.getvalue()

def mesh(d,width,height,relief,base,resolution):
    h,w=d.shape
    nx=max(2,round(resolution*w/max(w,h)))
    ny=max(2,round(resolution*h/max(w,h)))
    z=np.clip(np.asarray(Image.fromarray(d.astype(np.float32)).resize((nx,ny),Image.Resampling.BILINEAR)),0,1)
    x,y=np.meshgrid(np.linspace(-width/2,width/2,nx),np.linspace(height/2,-height/2,ny))
    top=np.stack((x,y,base+relief*z),axis=-1).reshape(-1,3)
    edge=np.array(list(range(nx))+[j*nx+nx-1 for j in range(1,ny)]+list(range(nx*ny-2,nx*(ny-1)-1,-1))+[j*nx for j in range(ny-2,0,-1)])
    n=len(top); e=len(edge)
    bottom=top[edge].copy();bottom[:,2]=0
    vertices=np.concatenate((top,bottom,[[0,0,0]])).astype(np.float32)
    i=(np.arange(ny-1)[:,None]*nx+np.arange(nx-1)).ravel()
    f1=np.stack((i,i+nx,i+1),axis=1)
    f2=np.stack((i+1,i+nx,i+nx+1),axis=1)
    j=np.arange(e); k=(j+1)%e
    faces=np.concatenate((f1,f2,np.stack((edge,edge[k],n+j),1),np.stack((edge[k],n+k,n+j),1),np.stack((np.full(e,n+e),n+j,n+k),1))).astype(np.int32)
    return vertices,faces,z

def stl(v,f):
    tri=v[f]
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    length=np.linalg.norm(n,axis=1)
    if (length==0).any(): raise ValueError("Degenerate triangles")
    rec=np.zeros(len(f),dtype=[("normal","<f4",(3,)),("vertices","<f4",(3,3)),("attribute","<u2")])
    rec["normal"]=n/length[:,None];rec["vertices"]=tri
    return b"Relief AI Pro".ljust(80,b" ")+struct.pack("<I",len(f))+rec.tobytes()
