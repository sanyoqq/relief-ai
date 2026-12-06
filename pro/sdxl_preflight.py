"""Offline synthetic SDXL smoke test; no user photos. Run from pro/.
Use a trusted local snapshot of stabilityai/stable-diffusion-xl-base-1.0
(CreativeML Open RAIL++-M). Manifest must be independently approved.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

def inventory(root):
    root = Path(root)
    if not (root / "model_index.json").is_file():
        raise RuntimeError("Missing local model_index.json")
    entries = sorted(root.rglob("*"))
    for p in entries:
        if p.is_symlink():
            raise RuntimeError("Symbolic links forbidden in model snapshot")
        if not (p.is_file() or p.is_dir()):
            raise RuntimeError("Non-regular model snapshot entry")
    files = [p for p in entries if p.is_file()]
    if not any(p.suffix == ".safetensors" for p in files):
        raise RuntimeError("Missing safetensors weights")
    result = {}
    for p in files:
        if p.suffix in {".bin", ".pt", ".pth", ".ckpt", ".py"}:
            raise RuntimeError("Unexpected executable or pickle model file")
        with p.open("rb") as f:
            result[p.relative_to(root).as_posix()] = hashlib.file_digest(f, "sha256").hexdigest()
    return result

def verify(root, manifest):
    actual = inventory(root)
    if actual != manifest:
        raise RuntimeError("Model snapshot SHA256 manifest mismatch")
    return actual

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--inventory", action="store_true", help="Print candidate hashes only; not provenance verification")
    parser.add_argument("--output", type=Path, default=Path("synthetic-sdxl"))
    args = parser.parse_args()
    if args.inventory:
        print(json.dumps(inventory(args.model), indent=2))
        return
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["RELIEF_SDXL_MODEL"] = str(args.model.resolve())
    os.environ["RELIEF_SDXL_MANIFEST"] = str(args.manifest.resolve())
    verify(args.model, json.loads(args.manifest.read_text()))
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable; no inference performed")
    print(json.dumps({"gpu": torch.cuda.get_device_name(0), "vram_bytes": torch.cuda.get_device_properties(0).total_memory, "torch": torch.__version__}))
    from PIL import Image, ImageDraw
    from sculpt import sculpt
    im = Image.new("RGB", (512, 640), "#637d91")
    d = ImageDraw.Draw(im)
    d.ellipse((100, 60, 410, 390), fill="#d9a583")
    d.ellipse((160, 155, 205, 190), fill="#293340")
    d.ellipse((300, 155, 345, 190), fill="#293340")
    d.polygon([(250, 190), (225, 260), (275, 260)], fill="#b17c65")
    d.arc((190, 260, 320, 330), 0, 180, fill="#7b4444", width=8)
    d.polygon([(50, 640), (130, 380), (380, 380), (470, 640)], fill="#546746")
    out = sculpt(im, seed=42, strength=.30)
    if out.size != im.size or out.tobytes() == im.tobytes():
        raise RuntimeError("Unexpected dimensions or unchanged synthetic image")
    args.output.mkdir(exist_ok=False)
    im.save(args.output / "source.png")
    out.save(args.output / "sculpt.png")
    print("Real SDXL smoke completed; identity and geometry quality not established")

if __name__ == "__main__":
    main()
