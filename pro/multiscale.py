"""Multi-scale neural depth fusion with robust local alignment and tapered seams."""
import numpy as np
from PIL import Image

def resize_depth(d, w, h):
    return np.asarray(Image.fromarray(np.asarray(d,dtype=np.float32)).resize((w,h),Image.Resampling.BILINEAR))

def fuse_depth(image, infer, coarse):
    """Refine the global depth with four overlapping neural crops, not RGB relief."""
    h,w=coarse.shape
    if min(h,w)<8: return coarse.copy()
    iw,ih=image.size
    result=np.zeros_like(coarse,dtype=np.float32)
    weights=np.zeros_like(result)
    for y0,y1 in [(0,round(h*.70)),(round(h*.30),h)]:
        for x0,x1 in [(0,round(w*.70)),(round(w*.30),w)]:
            crop=image.crop((round(x0*iw/w),round(y0*ih/h),round(x1*iw/w),round(y1*ih/h)))
            if min(crop.size)<2: continue
            tw,th=x1-x0,y1-y0
            local=resize_depth(infer(crop),tw,th)
            base=coarse[y0:y1,x0:x1]
            if not np.isfinite(local).all(): continue
            l10,l90=np.quantile(local,[.1,.9]); b10,b90=np.quantile(base,[.1,.9])
            if l90-l10<1e-5 or b90-b10<1e-5: continue
            scale=np.clip((b90-b10)/(l90-l10),.1,3.)
            aligned=(local-np.median(local))*scale+np.median(base)
            # Reject inconsistent crops rather than forcing depth discontinuities.
            if np.mean(np.abs(aligned-base))>.20: continue
            delta=np.clip(aligned-base,-.12,.12)
            yy,xx=np.mgrid[:th,:tw]
            edge=np.minimum.reduce([xx/(max(1,tw-1)),1-xx/(max(1,tw-1)),yy/(max(1,th-1)),1-yy/(max(1,th-1))])
            t=np.clip(edge/.18,0,1); weight=t*t*(3-2*t)
            result[y0:y1,x0:x1]+=delta*weight
            weights[y0:y1,x0:x1]+=weight
    return np.clip(coarse+.65*result/np.maximum(weights,1),0,1).astype(np.float32)
