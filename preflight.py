"""Report AI runtime availability without requiring a GPU on web-only hosts."""

import shutil

print("FFmpeg:", shutil.which("ffmpeg") or "unavailable")
try:
    import torch
except ImportError:
    print("PyTorch unavailable. Install requirements-ai.txt for AI experiments.")
else:
    print("Torch", torch.__version__, "CUDA runtime", torch.version.cuda)
    print(
        "Compute:", torch.cuda.get_device_name() if torch.cuda.is_available() else "CPU"
    )
