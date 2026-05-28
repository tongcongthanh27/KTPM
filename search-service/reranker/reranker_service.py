import logging
import os
import numpy as np
from typing import List, Tuple
from sentence_transformers import CrossEncoder

logger = logging.getLogger(__name__)

class RerankerService:
    _instance = None
    
    def __new__(cls):
        # Singleton pattern to hold the heavyweight model in memory
        if cls._instance is None:
            cls._instance = super(RerankerService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        # We can customize the model via environment variable. 
        # Using 'BAAI/bge-reranker-base' as it is highly performant for general use.
        self.model_name = os.getenv("RERANKER_MODEL", "BAAI/bge-reranker-base")
        
        logger.info(f"[RerankerService] Loading Cross-Encoder model '{self.model_name}' into memory...")
        try:
            # CPU explicitly defined to not override resources in standard deployment, 
            # but automatic handles CUDA if visible.
            self.model = CrossEncoder(self.model_name, max_length=512)
            self._initialized = True
            logger.info(f"[RerankerService] Model {self.model_name} loaded successfully.")
        except Exception as e:
            logger.error(f"[RerankerService] FAILED to initialize model: {e}")
            raise e

    def predict(self, query: str, texts: List[str]) -> List[float]:
        """
        Computes cross-attention relevance scores for each document given the user query.
        Returns raw scores. Higher is better.
        """
        if not query or not texts:
            return []
            
        try:
            # Cross-Encoder pairs input as [(query, doc1), (query, doc2), ...]
            pairs = [[query, text] for text in texts]
            
            logger.info(f"[RerankerService] Executing cross-encoder on {len(pairs)} candidates...")
            scores = self.model.predict(pairs, show_progress_bar=False)
            
            # Convert numpy array of float32 to regular floats
            return scores.tolist() if hasattr(scores, 'tolist') else [float(s) for s in scores]
            
        except Exception as e:
            logger.warning(f"[RerankerService] Prediction step failure: {e}")
            # Fallback to zero scores if prediction fails to not block the pipeline
            return [0.0] * len(texts)

    def rerank(self, query: str, candidates: List[Tuple[any, str]]) -> List[Tuple[any, float]]:
        """
        Takes a list of (original_object, concatenated_metadata_str)
        Returns a sorted list of (original_object, new_score) sorted by descending relevance.
        """
        if not candidates:
            return []
            
        texts = [item[1] for item in candidates]
        scores = self.predict(query, texts)
        
        # Combine objects with their computed scores
        scored_results = []
        for i, (original_object, _) in enumerate(candidates):
            # Handle potential score mapping anomalies
            score = float(scores[i]) if i < len(scores) else 0.0
            scored_results.append((original_object, score))
            
        # Sort by descending score
        scored_results.sort(key=lambda x: x[1], reverse=True)
        
        return scored_results
