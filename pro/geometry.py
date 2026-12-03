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

def separate_volume_detail(d, volume=1., detail=1., scale=2.):
    """Split depth into broad shape and signed geometric detail, in float32."""
    d=np.asarray(d,dtype=np.float32)
    if volume==1. and detail==1.:
        return d.copy()
    r=max(1,round(min(d.shape)*scale/100))
    # Separable normalized box filter with edge extension; no 8-bit conversion.
    def blur(a):
        for axis in (0,1):
            pads=[(0,0),(0,0)];pads[axis]=(r,r)
            p=np.pad(a,pads,mode="edge")
            pad0=[(0,0),(0,0)];pad0[axis]=(1,0)
            c=np.pad(np.cumsum(p,axis=axis,dtype=np.float64),pad0)
            hi=[slice(None),slice(None)];lo=hi.copy()
            hi[axis]=slice(2*r+1,None);lo[axis]=slice(None,-(2*r+1))
            a=((c[tuple(hi)]-c[tuple(lo)])/(2*r+1)).astype(np.float32)
        return a
    t=np.clip(d/.06,0,1)
    mask=t*t*(3-2*t)
    weight=blur(mask)
    broad=np.divide(blur(d*mask),weight,out=d.copy(),where=weight>1e-6)
    broad*=mask
    out=np.clip(volume*broad+detail*(d-broad),0,1)
    out[d<=0]=0
    return out.astype(np.float32)

def foreground_mask(d):
    """Experimental depth-based background connected to image borders."""
    from collections import deque
    d=np.asarray(d,dtype=np.float32)
    h,w=d.shape
    low,high=np.percentile(d,[12,92])
    threshold=low+.23*max(.05,high-low)
    eligible=d<=threshold
    visited=np.zeros((h,w),dtype=bool)
    q=deque()
    def add(y,x):
        if eligible[y,x] and not visited[y,x]:
            visited[y,x]=True
            q.append((y,x))
    for x in range(w):
        add(0,x);add(h-1,x)
    for y in range(h):
        add(y,0);add(y,w-1)
    while q:
        y,x=q.popleft()
        if y>0:add(y-1,x)
        if y+1<h:add(y+1,x)
        if x>0:add(y,x-1)
        if x+1<w:add(y,x+1)
    mask=(~visited).astype(np.float32)
    # Feather only inside the retained foreground; never restore cleared pixels.
    r=max(1,round(min(h,w)*.006))
    from PIL import ImageFilter
    soft=np.asarray(Image.fromarray((mask*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),dtype=np.float32)/255
    return mask*soft*soft*(3-2*soft)

def apply_background(d, mask, strength):
    return np.asarray(d,dtype=np.float32)*(1-strength+strength*mask)

def png16(d):
    out=io.BytesIO()
    Image.fromarray(np.rint(np.clip(d,0,1)*65535).astype(np.uint16)).save(out,format="PNG")
    return out.getvalue()

def mesh(d,width,height,relief,base,resolution):
    # Use physical dimensions for nearly isotropic CNC sampling even when
    # the network output crop has rounded or very coarse pixel dimensions.
    nx=max(2,round(resolution*width/max(width,height)))
    ny=max(2,round(resolution*height/max(width,height)))
    z=np.clip(np.asarray(Image.fromarray(d.astype(np.float32)).resize((nx,ny),Image.Resampling.BILINEAR)),0,1)
    top=np.empty((ny,nx,3),dtype=np.float32)
    top[:,:,0]=np.linspace(-width/2,width/2,nx,dtype=np.float32)[None,:]
    top[:,:,1]=np.linspace(height/2,-height/2,ny,dtype=np.float32)[:,None]
    top[:,:,2]=base+relief*z
    top=top.reshape(-1,3)
    edge=np.array(list(range(nx))+[j*nx+nx-1 for j in range(1,ny)]+list(range(nx*ny-2,nx*(ny-1)-1,-1))+[j*nx for j in range(ny-2,0,-1)],dtype=np.int32)
    n=len(top); e=len(edge)
    bottom=top[edge].copy();bottom[:,2]=0
    vertices=np.concatenate((top,bottom,np.zeros((1,3),dtype=np.float32)))
    i=(np.arange(ny-1,dtype=np.int32)[:,None]*nx+np.arange(nx-1,dtype=np.int32)).ravel()
    f1=np.stack((i,i+nx,i+1),axis=1)
    f2=np.stack((i+1,i+nx,i+nx+1),axis=1)
    j=np.arange(e,dtype=np.int32); k=(j+1)%e
    faces=np.concatenate((f1,f2,np.stack((edge,edge[k],n+j),1),np.stack((edge[k],n+k,n+j),1),np.stack((np.full(e,n+e,dtype=np.int32),n+j,n+k),1)))
    return vertices,faces,z

def write_stl(v,f,out):
    """Stream binary STL to a file-like sink."""
    # Bound temporary triangle/normal arrays for high-resolution CNC exports.
    out.write(b"Relief AI Pro".ljust(80,b" ")+struct.pack("<I",len(f)))
    dtype=[("normal","<f4",(3,)),("vertices","<f4",(3,3)),("attribute","<u2")]
    for offset in range(0,len(f),65536):
        tri=v[f[offset:offset+65536]]
        n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        length=np.linalg.norm(n,axis=1)
        if (length==0).any() or not np.isfinite(length).all():
            raise ValueError("Degenerate or nonfinite triangles")
        rec=np.zeros(len(tri),dtype=dtype)
        rec["normal"]=n/length[:,None];rec["vertices"]=tri
        out.write(rec.tobytes())

def stl(v,f):
    out=io.BytesIO()
    write_stl(v,f,out)
    return out.getvalue()
