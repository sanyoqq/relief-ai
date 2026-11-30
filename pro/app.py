"""Local-only API; model must be supplied explicitly, no automatic network uploads."""
import os, io, threading, zipfile
import numpy as np
from PIL import Image, ImageOps
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import Response, HTMLResponse
from pathlib import Path
from geometry import normalize, mesh, stl, png16

app=FastAPI(title="Relief AI Pro")
Image.MAX_IMAGE_PIXELS=24_000_000
lock=threading.Lock()
session=None

def model():
    global session
    if session is None:
        import onnxruntime as ort
        mode=os.getenv("RELIEF_DEVICE","cpu").lower()
        provider="CUDAExecutionProvider" if mode=="cuda" else "CPUExecutionProvider"
        if provider not in ort.get_available_providers(): raise RuntimeError("Requested provider unavailable")
        session=ort.InferenceSession(os.environ["RELIEF_MODEL"],providers=[provider])
        if session.get_providers()[0]!=provider: raise RuntimeError("Requested provider not active")
    return session

def depth(image):
    s=model()
    w,h=image.size
    scale=518/max(w,h); nw,nh=max(1,round(w*scale)),max(1,round(h*scale))
    x,y=(518-nw)//2,(518-nh)//2
    canvas=Image.new("RGB",(518,518),(127,127,127))
    canvas.paste(image.resize((nw,nh),Image.Resampling.LANCZOS),(x,y))
    inp=s.get_inputs()[0]
    if inp.type!="tensor(uint8)": raise RuntimeError("Expected DA3 uint8 NHWC model")
    raw=s.run(None,{inp.name:np.asarray(canvas)[None]})
    candidates=[np.squeeze(a) for a in raw if np.squeeze(a).ndim==2]
    if len(candidates)!=1: raise RuntimeError("Ambiguous depth output")
    d=candidates[0];dh,dw=d.shape
    d=d[round(y*dh/518):round((y+nh)*dh/518),round(x*dw/518):round((x+nw)*dw/518)]
    return normalize(-d)

@app.get("/")
def index():
    return HTMLResponse(Path(__file__).with_name("index.html").read_text(encoding="utf-8"))

@app.get("/api/health")
def health():
    return {"device_requested":os.getenv("RELIEF_DEVICE","cpu"),"model_loaded":session is not None}

@app.post("/api/relief")
def generate(file:UploadFile=File(...),width:float=Form(150,ge=10,le=1000),relief:float=Form(8,gt=0,le=50),base:float=Form(3,gt=0,le=50),resolution:int=Form(768,ge=128,le=1536)):
    if not lock.acquire(blocking=False): raise HTTPException(503,"Processor busy")
    try:
        data=file.file.read(25*1024*1024+1)
        if len(data)>25*1024*1024: raise HTTPException(413,"File too large")
        try:
            with Image.open(io.BytesIO(data)) as original:
                if original.width*original.height>24_000_000: raise ValueError("Too many pixels")
                image=ImageOps.exif_transpose(original).convert("RGB")
        except Exception: raise HTTPException(400,"Invalid image")
        height=width*image.height/image.width
        if not 10<=height<=2000: raise HTTPException(422,"Height outside supported range")
        d=depth(image);v,f,z=mesh(d,width,height,relief,base,resolution)
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("relief.stl",stl(v,f))
            archive.writestr("depth-16bit.png",png16(z))
        return Response(out.getvalue(),media_type="application/zip",headers={"Content-Disposition":"attachment; filename=relief-pro.zip"})
    except HTTPException: raise
    except Exception as exc:
        print(type(exc).__name__,str(exc))
        raise HTTPException(500,"Processing failed; inspect local server log")
    finally: lock.release()
