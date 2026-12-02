"""Optional offline U2-Net saliency inference; explicit local model only."""
import numpy as np
from PIL import Image

def saliency_mask(image, session, shape):
    inputs=session.get_inputs()
    if len(inputs)!=1 or inputs[0].type!="tensor(float)":
        raise ValueError("Expected U2-Net float32 input")
    inp=inputs[0]
    if list(inp.shape)[1:] != [3,320,320]:
        raise ValueError("Expected U2-Net NCHW 320x320")
    # Preserve object proportions instead of stretching portraits or panoramas.
    iw,ih=image.size
    scale=320/max(iw,ih)
    nw,nh=max(1,round(iw*scale)),max(1,round(ih*scale))
    x,y=(320-nw)//2,(320-nh)//2
    resized=np.asarray(image.convert("RGB").resize((nw,nh),Image.Resampling.BILINEAR))
    rgb=np.pad(resized,((y,320-nh-y),(x,320-nw-x),(0,0)),mode="edge").astype(np.float32)/255
    rgb=(rgb-np.array([.485,.456,.406],dtype=np.float32))/np.array([.229,.224,.225],dtype=np.float32)
    raw=np.squeeze(session.run([session.get_outputs()[0].name],{inp.name:rgb.transpose(2,0,1)[None]})[0])
    if raw.shape!=(320,320) or not np.isfinite(raw).all():
        raise ValueError("Invalid U2-Net output")
    raw=raw[y:y+nh,x:x+nw]
    lo,hi=float(raw.min()),float(raw.max())
    if hi-lo<1e-6:
        raise ValueError("Flat segmentation mask")
    alpha=np.clip((raw-lo)/(hi-lo),0,1).astype(np.float32)
    h,w=shape
    alpha=np.asarray(Image.fromarray(alpha).resize((w,h),Image.Resampling.BILINEAR))
    t=np.clip((alpha-.08)/.84,0,1)
    return (t*t*(3-2*t)).astype(np.float32)
