import logging
from fastapi import APIRouter, HTTPException, status, File, UploadFile, Form
from typing import List

from models.search import SearchRequest, SearchResponse, SearchProduct, SearchFilters
from services.search_service import SearchService, SearchServiceError
from services.vector_service import VectorSearchService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Search"])
_service = SearchService()
_vector_service = VectorSearchService()

@router.post("/search/image", response_model=List[SearchProduct])
async def perform_image_search(
    file: UploadFile = File(...),
    limit: int = 10
):
    """
    Reverse Image Search: Upload an image to find visually similar products
    across the product catalog using SigLIP AI embedding.
    """
    logger.info("[api.search] Received image search request, filename=%s", file.filename)
    try:
        contents = await file.read()
        results = _vector_service.search_by_image(contents, limit=limit)
        return results
    except Exception as exc:
        logger.exception("[api.search] Image search runtime failure | error=%s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal AI processing failure occurred."
        )

@router.post("/search", response_model=SearchResponse)
async def perform_search(request: SearchRequest):
    """
    Execute a product search with given filters, sorting, and pagination.
    Supports plain text search via raw SQL and semantic matching context.
    """
    logger.info(
        "[api.search] received | query=%s | filters=%s | sort=%s | page=%s | size=%s",
        request.query,
        request.filters.model_dump(),
        request.sort.model_dump(),
        request.pagination.page,
        request.pagination.size,
    )

    try:
        # Connection to advanced vector search subsystem!
        # If user provides a textual prompt, bypass legacy SQL and use Deep Hybrid Retrieval.
        if request.query and request.query.strip():
            logger.info("[api.search] Executing vector hybrid search engine for query=%s", request.query)
            
            try:
                # Execute AI Retrieval (Combines BM25 + Dense Vector + Metadata Filters automatically)
                vector_results = _vector_service.hybrid_search(
                    text_query=request.query,
                    filters=request.filters,
                    limit=request.pagination.size
                )
                
                if vector_results:
                    return SearchResponse(
                        query=request.query,
                        filters=request.filters,
                        sort=request.sort,
                        pagination=request.pagination, # Keep user requested page meta
                        total=len(vector_results),
                        items=vector_results,
                        llm_context=f"Context enriched via AI semantic analysis. Found {len(vector_results)} highly relevant matches."
                    )
                else:
                    logger.info("[api.search] Vector search returned empty, falling back to SQL search.")
            except Exception as vector_exc:
                logger.warning("[api.search] Vector search failed: %s. Falling back to SQL search.", vector_exc)

        # Fallback to standard synchronous SQL search logic for non-semantic empty prompt pagination / browsing
        logger.info("[api.search] Executing legacy relational SQL search for browsing fallback.")
        result = _service.search(request)
        return result
    except SearchServiceError as exc:
        logger.exception("[api.search] service logic failed | error=%s", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )
    except Exception as exc:
        logger.exception("[api.search] unexpected runtime failure | error=%s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal search engine failure occurred."
        )

@router.post("/search/hybrid", response_model=List[SearchProduct])
async def perform_hybrid_search(
    text_query: str = Form(None),
    file: UploadFile = File(None),
    limit: int = Form(10),
    brand: str = Form(None),
    category: str = Form(None),
    price_min: int = Form(None),
    price_max: int = Form(None)
):
    """
    Advanced Hybrid Search: Combine Image vision and Text context seamlessly.
    Supports dynamic multi-modal fusion AND metadata pre-filtering.
    """
    logger.info(
        "[api.search] Received hybrid search. text=%s, image=%s, filters(brand=%s, cat=%s, p=%s-%s)",
        text_query,
        file is not None,
        brand, category, price_min, price_max
    )
    
    # Ensure input present
    if not text_query and not file:
         raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Hybrid search requires at least a text_query or an uploaded image file."
        )

    # Assemble application filters
    search_filters = SearchFilters(
        brand=brand,
        category=category,
        price_min=price_min,
        price_max=price_max
    )

    try:
        contents = await file.read() if file else None
        results = _vector_service.hybrid_search(
            text_query=text_query,
            image_bytes=contents,
            filters=search_filters,
            limit=limit
        )
        return results
    except Exception as exc:
        logger.exception("[api.search] Hybrid search runtime failure | error=%s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal AI processing failure occurred during hybrid fusion."
        )

