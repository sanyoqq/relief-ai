"""Local-only API; model must be supplied explicitly, no automatic network uploads."""
import os, io, threading, zipfile, json
import numpy as np
from PIL import Image, ImageOps, ImageFilter
from typing import Literal
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import Response, HTMLResponse
from pathlib import Path
from geometry import normalize, mesh, write_stl, png16, separate_volume_detail, foreground_mask, apply_background

from segmentation import saliency_mask
from sculpt import sculpt

app=FastAPI(title="Relief AI Pro")
Image.MAX_IMAGE_PIXELS=24_000_000
lock=threading.Lock()
session=None
seg_session=None

def model():
    global session
    if session is None:
        import onnxruntime as ort
        mode=os.getenv("RELIEF_DEVICE","cpu").strip().lower()
        if mode not in ("cpu","cuda"):
            raise RuntimeError("RELIEF_DEVICE must be cpu or cuda")
        provider="CUDAExecutionProvider" if mode=="cuda" else "CPUExecutionProvider"
        if provider not in ort.get_available_providers(): raise RuntimeError("Requested provider unavailable")
        candidate=ort.InferenceSession(os.environ["RELIEF_MODEL"],providers=[provider])
        if candidate.get_providers()[0]!=provider: raise RuntimeError("Requested provider not active")
        session=candidate
    return session

def segmentation_model():
    global seg_session
    if seg_session is None:
        import onnxruntime as ort
        path=os.getenv("RELIEF_SEGMENTATION_MODEL")
        if not path:
            raise HTTPException(503,"Local U2-Net model not configured")
        seg_session=ort.InferenceSession(path,providers=["CPUExecutionProvider"])
    return seg_session

def photo_rgb(image):
    """Match prepare_pair's white background without retaining hidden RGB."""
    rgba=ImageOps.exif_transpose(image).convert("RGBA")
    canvas=Image.new("RGB",rgba.size,"white")
    canvas.paste(rgba,(0,0),rgba)
    return canvas


def prepare_photo(image, mode):
    """Bounded local tonal preparation, not generative reconstruction."""
    if mode == "original":
        return image
    w,h=image.size
    scale=min(1.,1024/max(w,h))
    im=image.resize((max(1,round(w*scale)),max(1,round(h*scale))),Image.Resampling.LANCZOS)
    lum=ImageOps.grayscale(im)
    r=max(1.,min(im.size)*.025)
    l=np.asarray(lum,dtype=np.float32)/255
    broad=np.asarray(lum.filter(ImageFilter.GaussianBlur(r)),dtype=np.float32)/255
    fine=np.asarray(lum.filter(ImageFilter.GaussianBlur(max(.5,r*.18))),dtype=np.float32)/255
    clay=np.clip(.65+.38*(broad-.5)+.78*(fine-broad)+.65*(l-fine),0,1)
    return Image.fromarray(np.rint(clay*255).astype(np.uint8)).convert("RGB")

def composition_report(original, prepared):
    """Bounded edge alignment diagnostic; not an identity or quality score."""
    def edges(im):
        a=np.asarray(ImageOps.grayscale(im).resize((128,128),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(1)),dtype=np.float32)
        dy,dx=np.gradient(a)
        return np.hypot(dx,dy)
    a,b=edges(original),edges(prepared)
    # Fixed interior crop avoids wraparound and unequal overlap.
    x=a[12:-12,12:-12].ravel()
    x=x-x.mean()
    nx=float(np.linalg.norm(x))
    if nx<1e-5:
        return {"status":"inconclusive","reason":"insufficient source edges"}
    scores=[]
    for dy in range(-12,13,2):
        for dx in range(-12,13,2):
            y=b[12+dy:116+dy,12+dx:116+dx].ravel()
            y=y-y.mean()
            ny=float(np.linalg.norm(y))
            if ny>1e-5:
                scores.append((float(np.dot(x,y)/(nx*ny)),dx,dy))
    if not scores:
        return {"status":"inconclusive","reason":"insufficient prepared edges"}
    zero=next((v for v,dx,dy in scores if dx==dy==0),None)
    if zero is None:
        return {"status":"inconclusive","reason":"insufficient aligned edges"}
    best,dx,dy=max(scores,key=lambda t:(t[0],-abs(t[1])-abs(t[2])))
    status="inconclusive" if best<.25 else ("possible_shift" if max(abs(dx),abs(dy))>=4 and best-zero>=.08 else "no_clear_shift")
    return {"status":status,"dx_fraction":dx/128,"dy_fraction":dy/128,"aligned_correlation":round(zero,4),"best_correlation":round(best,4),"search_limit_fraction":12/128}

def depth(image, mirrored=False, padding='neutral'):
    if mirrored:
        a=depth(image,padding=padding)
        b=depth(ImageOps.mirror(image),padding=padding)[:,::-1]
        if a.shape!=b.shape: raise ValueError('Mirrored depth shape mismatch')
        # Suppress orientation-dependent artifacts without changing the default path.
        return ((a+b)*.5).astype(np.float32)
    s=model()
    w,h=image.size
    scale=518/max(w,h); nw,nh=max(1,round(w*scale)),max(1,round(h*scale))
    x,y=(518-nw)//2,(518-nh)//2
    canvas=Image.new("RGB",(518,518),(127,127,127))
    resized=image.resize((nw,nh),Image.Resampling.LANCZOS)
    canvas.paste(resized,(x,y))
    if padding=='edge':
        canvas=Image.fromarray(np.pad(np.asarray(resized),((y,518-nh-y),(x,518-nw-x),(0,0)),mode='edge'))
    inp=s.get_inputs()[0]
    if inp.type!="tensor(uint8)": raise RuntimeError("Expected DA3 uint8 NHWC model")
    raw=s.run(None,{inp.name:np.asarray(canvas)[None]})
    candidates=[np.squeeze(a) for a in raw if np.squeeze(a).ndim==2]
    if len(candidates)!=1: raise RuntimeError("Ambiguous depth output")
    d=candidates[0];dh,dw=d.shape
    if not dh or not dw or not np.isfinite(d).all():
        raise RuntimeError("Invalid DA3 depth output")
    # Keep at least one output sample for extremely thin inputs and coarse models.
    x0=min(dw-1,round(x*dw/518)); x1=max(x0+1,round((x+nw)*dw/518))
    y0=min(dh-1,round(y*dh/518)); y1=max(y0+1,round((y+nh)*dh/518))
    d=d[y0:y1,x0:x1]
    return normalize(-d)

@app.get("/")
def index():
    return HTMLResponse(Path(__file__).with_name("index.html").read_text(encoding="utf-8"))

@app.get("/api/health")
def health():
    return {"device_requested":os.getenv("RELIEF_DEVICE","cpu"),"model_loaded":session is not None}

@app.post("/api/relief")
def generate(file:UploadFile=File(...),width:float=Form(150,ge=10,le=1000),relief:float=Form(8,gt=0,le=50),base:float=Form(3,gt=0,le=50),resolution:int=Form(768,ge=128,le=1536),preparation:Literal['original','clay','generative','external']=Form('original'),prepared_file:UploadFile|None=File(None),sculpt_strength:float=Form(.30,ge=.15,le=.45),sculpt_seed:int=Form(42,ge=0,le=4294967295),compare_original:bool=Form(False),volume:float=Form(100,ge=0,le=200),detail:float=Form(100,ge=0,le=250),detail_scale:float=Form(2,ge=1,le=6),background_mode:Literal['keep','remove']=Form('keep'),background:float=Form(100,ge=0,le=100),background_method:Literal['depth','neural']=Form('depth'),depth_ensemble:Literal['single','mirror']=Form('single'),depth_padding:Literal['neutral','edge']=Form('neutral'),foreground_range:Literal['global','subject']=Form('global')):
    if not lock.acquire(blocking=False): raise HTTPException(503,"Processor busy")
    try:
        data=file.file.read(25*1024*1024+1)
        if len(data)>25*1024*1024: raise HTTPException(413,"File too large")
        try:
            with Image.open(io.BytesIO(data)) as original:
                if original.width*original.height>24_000_000: raise ValueError("Too many pixels")
                image=photo_rgb(original)
        except Exception: raise HTTPException(400,"Invalid image")
        height=width*image.height/image.width
        if not 10<=height<=2000: raise HTTPException(422,"Height outside supported range")
        if preparation=='external':
            if prepared_file is None: raise HTTPException(422,"Prepared sculpture image required")
            prepared_data=prepared_file.file.read(25*1024*1024+1)
            if len(prepared_data)>25*1024*1024: raise HTTPException(413,"Prepared image too large")
            try:
                with Image.open(io.BytesIO(prepared_data)) as p:
                    if p.width*p.height>24_000_000: raise ValueError("Too many pixels")
                    prepared=photo_rgb(p)
            except Exception: raise HTTPException(400,"Invalid prepared image")
            if max(prepared.width*image.height, image.width*prepared.height)*100 > min(prepared.width*image.height, image.width*prepared.height)*102:
                raise HTTPException(422,"Prepared image must match original aspect ratio within 2 percent")
        elif preparation=='generative':
            prepared=sculpt(image,strength=sculpt_strength,seed=sculpt_seed)
        else:
            prepared=prepare_photo(image,preparation)
        def process(source):
            raw=depth(source,mirrored=depth_ensemble=='mirror',padding=depth_padding)
            mask=None
            if background_mode=='remove':
                mask=saliency_mask(image,segmentation_model(),raw.shape) if background_method=='neural' else foreground_mask(raw)
            if foreground_range=='subject' and mask is not None and background>0:
                subject=raw[mask>=.85]
                if subject.size>=32:
                    lo,hi=np.percentile(subject,[1,99])
                    if hi-lo>=.05:
                        subject_depth=np.clip((raw-lo)/(hi-lo),0,1).astype(np.float32)
                        raw=raw+(subject_depth-raw)*(background/100)
            d=separate_volume_detail(raw,volume/100,detail/100,detail_scale)
            if mask is not None:
                d=apply_background(d,mask,background/100)
            v,f,z=mesh(d,width,height,relief,base,resolution)
            return v,f,z,mask
        v,f,z,mask=process(prepared)
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as archive:
            with archive.open("relief.stl","w") as sink:
                write_stl(v,f,sink)
            archive.writestr("depth-16bit.png",png16(z))
            if mask is not None:
                archive.writestr("foreground-mask.png",png16(mask))
            if compare_original and preparation!="original":
                del v,f
                bv,bf,bz,bmask=process(image)
                with archive.open("original-relief.stl","w") as sink:
                    write_stl(bv,bf,sink)
                archive.writestr("original-depth-16bit.png",png16(bz))
            if preparation != "original":
                preview=io.BytesIO();prepared.save(preview,format="PNG")
                archive.writestr("prepared-photo.png",preview.getvalue())
                archive.writestr("composition.json",json.dumps(composition_report(image,prepared),allow_nan=False))
        return Response(out.getvalue(),media_type="application/zip",headers={"Content-Disposition":"attachment; filename=relief-pro.zip"})
    except HTTPException: raise
    except Exception as exc:
        print(type(exc).__name__,str(exc))
        raise HTTPException(500,"Processing failed; inspect local server log")
    finally: lock.release()


@app.post("/api/compare-composition")
def compare_composition(file:UploadFile=File(...), prepared_file:UploadFile=File(...),
                        source_mask:UploadFile=File(...), prepared_mask:UploadFile=File(...)):
    """CPU-only comparison using explicit, independently supplied binary masks."""
    from composition import compare_masks
    from prepare_pair import prepare_pair
    from tempfile import TemporaryDirectory
    def read(upload, mask=False):
        data=upload.file.read(25*1024*1024+1)
        if len(data)>25*1024*1024:
            raise HTTPException(413,"File too large")
        try:
            with Image.open(io.BytesIO(data)) as im:
                if getattr(im, "n_frames", 1) != 1:
                    raise ValueError("Expected a single-frame image")
                if im.width*im.height>24_000_000:
                    raise ValueError("Too many pixels")
                im=ImageOps.exif_transpose(im)
                if mask:
                    if im.mode not in ("1","L") or not set(im.convert("L").getdata()).issubset({0,255}):
                        raise ValueError("Expected binary grayscale mask")
                    return im.convert("L")
                # Preserve alpha until prepare_pair composites onto its white canvas.
                return im.convert("RGBA")
        except Exception:
            raise HTTPException(400,"Invalid image or binary mask")
    if not lock.acquire(blocking=False):
        raise HTTPException(503,"Processor busy")
    try:
        return _compare_composition_locked(file, prepared_file, source_mask, prepared_mask, read, compare_masks, prepare_pair, TemporaryDirectory)
    finally:
        lock.release()


def _compare_composition_locked(file, prepared_file, source_mask, prepared_mask, read, compare_masks, prepare_pair, TemporaryDirectory):
    a,b=read(file),read(prepared_file)
    if max(b.width*a.height, a.width*b.height)*100 > min(b.width*a.height, a.width*b.height)*102:
        raise HTTPException(422,"Prepared image must match original aspect ratio within 2 percent")
    ma,mb=read(source_mask,True),read(prepared_mask,True)
    if ma.size!=a.size or mb.size!=b.size:
        raise HTTPException(422,"Masks must match their respective photos")
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        for im,name in ((a,"a"),(b,"b")):
            im.save(root/(name+".png"))
        pa,pb=prepare_pair(root/"a.png",root/"b.png",root/"pair",size=512)
        def grid(mask):
            resized=ImageOps.contain(mask,(512,512),Image.Resampling.NEAREST)
            canvas=Image.new("L",(512,512),0)
            canvas.paste(resized,((512-resized.width)//2,(512-resized.height)//2))
            return (np.asarray(canvas)>0).astype(np.uint8).tolist()
        ga,gb=grid(ma),grid(mb)
        # Do not silently interpret a vanished or empty foreground as a match.
        if not any(map(any,ga)) or not any(map(any,gb)):
            raise HTTPException(422,"Both masks must contain foreground on the comparison canvas")
        with Image.open(pa) as x, Image.open(pb) as y:
            edge=composition_report(x,y)
        return {"silhouette":compare_masks(ga,gb),
                "edges":edge,"canvas_size":512,"mask_source":"user_supplied",
                "inference":False}
