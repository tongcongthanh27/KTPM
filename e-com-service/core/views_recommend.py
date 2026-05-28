"""Recommend view — Django REST Framework.

Replaces api/recommend.py (FastAPI router).
Returns product recommendations from search-service or CSV fallback.
"""

from __future__ import annotations

import logging

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
import random

from services.db_service import search_products, get_user_history, get_product_by_id
from utils.ai_model import predict_next_product


logger = logging.getLogger(__name__)

class RecommendView(APIView):
    """Recommendation endpoint — GET /recommend/<user_id>."""

    def get(self, request: Request, user_id: str) -> Response:
        # 1. Get user behavior sequence from Neo4j
        history = get_user_history(user_id, limit=10)
        
        # 2. Use AI model to predict next product if history exists
        ai_product_id = None
        ai_recommendation = None
        
        if history:
            ai_product_id = predict_next_product(history)
            if ai_product_id:
                ai_recommendation = get_product_by_id(ai_product_id)

        # 3. Get general recommendations based on behavior or query
        query: str = request.query_params.get("query", "").strip()
        preferred_brand: str | None = request.query_params.get("brand")
        
        if not query:
            # DYNAMIC DIVERSE FALLBACK FOR HOME PAGE
            # Drop the brand constraint so we get diverse items
            preferred_brand = None
            
            # Build a pool of diverse queries based on history + broad categories
            candidate_queries = ["sách", "thời trang", "điện thoại", "laptop", "làm đẹp", "màn hình", "quần lót", "áo", "sạc", "máy tính"]
            
            if ai_recommendation and ai_recommendation.get("product_type"):
                candidate_queries.append(ai_recommendation["product_type"])
            
            # Add up to 3 recent categories/types from user history
            for h_id in history[:3]:
                prod = get_product_by_id(h_id)
                if prod:
                    if prod.get("product_type"): candidate_queries.append(prod["product_type"])
                    if prod.get("category"): candidate_queries.append(prod["category"])
            
            # Pick a random keyword from the diverse pool
            query = random.choice(candidate_queries)

        logger.info(
            "[api.recommend] Request | user_id=%s | history_len=%d | ai_suggested=%s | query=%s", 
            user_id, len(history), ai_product_id, query
        )

        items = search_products(query=query, limit=5, preferred_brand=preferred_brand)
        
        # Filter out the AI recommendation from general items to avoid duplication
        if ai_product_id:
            items = [item for item in items if str(item.get("id")) != str(ai_product_id)]

        # Annotate recommendation items so frontend can show a badge/tag
        for it in items:
            try:
                it.setdefault("recommended", True)
                it.setdefault("recommendation_type", "general")
            except Exception:
                continue

        if ai_recommendation:
            ai_recommendation.setdefault("recommended", True)
            ai_recommendation.setdefault("recommendation_type", "ai")

        return Response({
            "user_id": user_id,
            "ai_recommendation": ai_recommendation,
            "general_recommendations": items,
            "user_history": history,
        })
