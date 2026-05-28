import os
import logging
from typing import List, Union
from PIL import Image
import torch
from transformers import AutoProcessor, AutoModel
import numpy as np

logger = logging.getLogger(__name__)

class SigLIPEncoder:
    """
    Wrapper for SigLIP models to extract shared space embeddings for text and images.
    Recommends google/siglip-so400m-patch14-384 for production quality.
    Use google/siglip-base-patch16-224 for faster CPU-based iterations.
    """
    
    def __init__(self, model_name: str = None):
        # Defaults to the plan's recommended model if not specified via ENV
        self.model_name = model_name or os.getenv("SIGLIP_MODEL_NAME", "google/siglip-so400m-patch14-384")
        
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._model = None
        self._processor = None
        
        logger.info(f"[SigLIP] Initialization targeted at device={self.device} with model={self.model_name}")

    def _ensure_loaded(self):
        if self._model is None:
            logger.info(f"[SigLIP] Loading model '{self.model_name}' into memory. This may take a few moments...")
            try:
                self._processor = AutoProcessor.from_pretrained(self.model_name)
                # Automatically use bfloat16 or float16 if CUDA is available for speed & memory efficiency
                torch_dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
                
                self._model = AutoModel.from_pretrained(self.model_name, torch_dtype=torch_dtype)
                self._model.to(self.device)
                self._model.eval()
                logger.info("[SigLIP] Model fully loaded and ready.")
            except Exception as e:
                logger.error(f"[SigLIP] FAILED to load model: {e}")
                raise e

    @torch.no_grad()
    def get_image_embedding(self, image: Image.Image) -> List[float]:
        """Generate a normalized embedding vector for a PIL image."""
        self._ensure_loaded()
        
        # Ensure image is in RGB mode (remove alpha channels)
        if image.mode != "RGB":
            image = image.convert("RGB")
            
        # Manually perform conversion to avoid internal HuggingFace tensor validation logic bugs on mixed environments
        inputs_raw = self._processor(images=[image], return_tensors=None)
        # Pure python list bridging completely side-steps Numpy/Torch version mismatch crashes
        inputs = {k: torch.tensor(np.array(v).tolist()).to(self.device) for k, v in inputs_raw.items()}

        if torch.cuda.is_available():
            inputs = {k: v.to(dtype=self._model.dtype) if k == "pixel_values" else v for k, v in inputs.items()}
            
        features = self._model.get_image_features(**inputs)
        
        # Normalize the embedding (SigLIP uses normalized vector space for cosine sim)
        features = features / features.norm(p=2, dim=-1, keepdim=True)
        return features.cpu().float().tolist()[0]

    @torch.no_grad()
    def get_text_embedding(self, text: str) -> List[float]:
        """Generate a normalized embedding vector for a text string."""
        self._ensure_loaded()
        
        inputs = self._processor(text=[text], padding="max_length", return_tensors="pt").to(self.device)
        features = self._model.get_text_features(**inputs)
        
        # Normalize the embedding
        features = features / features.norm(p=2, dim=-1, keepdim=True)
        return features.cpu().float().tolist()[0]

    @torch.no_grad()
    def get_batch_image_embeddings(self, images: List[Image.Image]) -> List[List[float]]:
        """Process a batch of PIL images efficiently."""
        if not images:
            return []
            
        self._ensure_loaded()
        processed_images = [img.convert("RGB") if img.mode != "RGB" else img for img in images]
        
        # Manually perform conversion to bypass brittle HuggingFace tensor generation validation logic
        inputs_raw = self._processor(images=processed_images, return_tensors=None)
        # Neutralize Numpy 2 ABI mismatch using pure Python bridge
        inputs = {k: torch.tensor(np.array(v).tolist()).to(self.device) for k, v in inputs_raw.items()}

        if torch.cuda.is_available():
            inputs = {k: v.to(dtype=self._model.dtype) if k == "pixel_values" else v for k, v in inputs.items()}
            
        features = self._model.get_image_features(**inputs)
        features = features / features.norm(p=2, dim=-1, keepdim=True)
        return features.cpu().float().tolist()
