import os
import json
import numpy as np
import tensorflow as tf
from utils.config import settings

# Load model and tokens at module level for caching
_MODEL = None
_ID_TO_TOKEN = None
_TOKEN_TO_ID = None

def load_ai_model():
    global _MODEL, _ID_TO_TOKEN, _TOKEN_TO_ID
    if _MODEL is not None:
        return _MODEL, _ID_TO_TOKEN, _TOKEN_TO_ID
    
    # Path relative to e-com-service root
    # Project structure:
    # /e-com/
    #   model_best.keras
    #   product_tokens.json
    #   e-com-service/
    #     utils/
    #       ai_model.py
    
    # Check current directory and parents for the model files
    current_dir = os.path.dirname(os.path.abspath(__file__)) # utils/
    base_dir = os.path.dirname(os.path.dirname(current_dir)) # e-com/
    
    model_path = os.path.join(base_dir, "model_best.keras")
    token_path = os.path.join(base_dir, "product_tokens.json")
    
    # Alternative path if running inside docker where project root might be different
    if not os.path.exists(model_path):
        model_path = os.path.join("/app", "model_best.keras")
        token_path = os.path.join("/app", "product_tokens.json")
    
    if not os.path.exists(model_path):
        print(f"AI model not found at {model_path}")
        return None, None, None
        
    try:
        _MODEL = tf.keras.models.load_model(model_path)
        with open(token_path, 'r') as f:
            _ID_TO_TOKEN = json.load(f)
            _TOKEN_TO_ID = {int(v): k for k, v in _ID_TO_TOKEN.items()}
    except Exception as e:
        print(f"Error loading AI model: {e}")
        return None, None, None
        
    return _MODEL, _ID_TO_TOKEN, _TOKEN_TO_ID

def predict_next_product(product_ids):
    """
    Predict next product based on a sequence of product IDs.
    product_ids: list of strings or ints
    """
    model, id_to_token, token_to_id = load_ai_model()
    if model is None:
        return None
        
    # Preprocess
    window_size = 5
    # Input to model was strings in tokenization, but id_to_token has string keys
    token_seq = [id_to_token.get(str(pid), 0) for pid in product_ids[-window_size:]]
    
    # Pad if shorter
    if len(token_seq) < window_size:
        token_seq = [0] * (window_size - len(token_seq)) + token_seq
        
    X = np.array([token_seq])
    prediction = model.predict(X, verbose=0)
    token_pred = np.argmax(prediction[0])
    
    return token_to_id.get(token_pred) # Returns product ID string
