# Relief AI Pro — experimental local server

Python 3.11. Install requirements then choose ONE runtime:
```sh
pip install -r requirements.txt
pip install onnxruntime==1.22.0
# OR for compatible NVIDIA CUDA/cuDNN: pip install onnxruntime-gpu==1.22.0
```
Supply a reviewed local DA3 Small ONNX model (uint8 NHWC 518x518, single depth output), set RELIEF_MODEL to its path and RELIEF_DEVICE to cpu or cuda. Run from pro/:
```sh
uvicorn app:app --host 127.0.0.1 --port 8000
```
Open http://localhost:8000. No automatic model download or external image transfer. Do not expose this unauthenticated development API to a network. CUDA inference, model output compatibility and actual image quality are not yet verified. No generative preprocessing or 3D viewer yet. Existing browser app unchanged.
