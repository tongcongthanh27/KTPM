import logging
from io import BytesIO
import numpy as np
from PIL import Image
import easyocr

logger = logging.getLogger(__name__)

class OCRService:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(OCRService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        logger.info("[OCRService] Initializing EasyOCR Reader for English and Vietnamese (CPU)...")
        try:
            # Load detection and recognition models for Vietnamese and English. 
            # gpu=False forces execution on CPU to conserve resources in standard container configs.
            self.reader = easyocr.Reader(['vi', 'en'], gpu=False, verbose=False)
            self._initialized = True
            logger.info("[OCRService] Model successfully loaded into memory.")
        except Exception as e:
            logger.error(f"[OCRService] FAILED initialization: {e}")
            raise e

    def extract_text_from_bytes(self, image_bytes: bytes) -> str:
        """
        Extracts all recognized text snippets from raw image bytes and joins them.
        Returns lowercase string of space-separated words.
        """
        if not image_bytes:
            return ""
            
        try:
            # Convert image bytes to numpy array (required by easyocr)
            image = Image.open(BytesIO(image_bytes)).convert("RGB")
            img_np = np.array(image)
            
            logger.info(f"[OCRService] Scanning image for text...")
            results = self.reader.readtext(img_np)
            
            # Extract just the text string from each box result, e.g. ([[box]], "text", confidence)
            words = [res[1] for res in results if res[2] > 0.2]
            
            combined = " ".join(words).strip()
            if combined:
                logger.info(f"[OCRService] Successfully detected text: '{combined[:50]}...'")
            else:
                logger.info("[OCRService] No text detected in image.")
            
            return combined.lower()

        except Exception as e:
            logger.warning(f"[OCRService] Error scanning image: {e}")
            return ""
