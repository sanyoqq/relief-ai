"""Optional local SDXL image-to-image sculptural preparation. No remote inference."""
import os
from pathlib import Path
from PIL import Image, ImageOps

_pipeline=None
def pipeline():
    global _pipeline
    if _pipeline is None:
        path=Path(os.environ["RELIEF_SDXL_MODEL"]).resolve()
        if not (path/"model_index.json").is_file(): raise RuntimeError("Local SDXL directory required")
        # Approval is supplied by the local operator, never by an API request.
        from sdxl_preflight import verify
        import json
        manifest = os.getenv("RELIEF_SDXL_MANIFEST")
        if not manifest:
            raise RuntimeError("Independently approved SDXL manifest required")
        verify(path, json.loads(Path(manifest).read_text(encoding="utf-8")))
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        import torch
        from diffusers import StableDiffusionXLImg2ImgPipeline
        if not torch.cuda.is_available(): raise RuntimeError("CUDA GPU required for SDXL")
        candidate=StableDiffusionXLImg2ImgPipeline.from_pretrained(str(path),torch_dtype=torch.float16,local_files_only=True,use_safetensors=True)
        candidate.enable_model_cpu_offload()
        _pipeline=candidate
    return _pipeline

def sculpt(image, strength=.30, seed=42, runner=None):
    if not .15<=strength<=.45: raise ValueError("Invalid sculpt strength")
    w,h=image.size
    scale=min(1024/max(w,h),(786432/(w*h))**.5)
    nw,nh=max(1,round(w*scale)),max(1,round(h*scale))
    if min(nw,nh)<64: raise ValueError("Image too narrow for SDXL")
    cw,ch=((nw+63)//64)*64,((nh+63)//64)*64
    x,y=(cw-nw)//2,(ch-nh)//2
    canvas=Image.new("RGB",(cw,ch),(128,128,128))
    canvas.paste(image.convert("RGB").resize((nw,nh),Image.Resampling.LANCZOS),(x,y))
    args=dict(prompt="Front-facing monochrome ivory bas-relief sculpture of the exact source photograph, preserve identity, pose, anatomy, composition, eyes, hair, fur and fine carved details, soft even illumination, realistic sculptural volume",negative_prompt="changed identity, extra limbs, extra eyes, altered pose, different composition, flat drawing, harsh shadows, text, frame",image=canvas,strength=strength,num_inference_steps=30,guidance_scale=5.0)
    if runner is None:
        runner=pipeline()
        import torch
        args["generator"]=torch.Generator(device="cpu").manual_seed(seed)
    result=runner(**args).images[0]
    if result.size!=(cw,ch): raise RuntimeError("Unexpected SDXL dimensions")
    return result.convert("RGB").crop((x,y,x+nw,y+nh))
