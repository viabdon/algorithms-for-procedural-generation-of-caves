from __future__ import annotations


def detect_torch_device() -> str:
    """Retorna 'cuda', 'mps' ou 'cpu'. No PyTorch, GPUs AMD com ROCm também usam a API CUDA."""
    try:
        import torch
    except ImportError:
        return "cpu"

    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"
