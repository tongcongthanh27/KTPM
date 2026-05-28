"""Database-like service that prefers search-service and falls back to local CSV."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List
from urllib import error, request as urlrequest

import pandas as pd
from neo4j import GraphDatabase

from utils.config import settings


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PRODUCT_CSV = PROJECT_ROOT / "data" / "product.csv"

_PRODUCT_DF: pd.DataFrame | None = None


def _load_products() -> pd.DataFrame:
	global _PRODUCT_DF
	if _PRODUCT_DF is not None:
		return _PRODUCT_DF

	if not DEFAULT_PRODUCT_CSV.exists():
		raise FileNotFoundError(f"Product data not found: {DEFAULT_PRODUCT_CSV}")

	df = pd.read_csv(DEFAULT_PRODUCT_CSV)
	for col in ["name", "short_description", "description"]:
		if col in df.columns:
			df[col] = df[col].fillna("").astype(str)

	if "price" in df.columns:
		df["price"] = pd.to_numeric(df["price"], errors="coerce")
	if "stock" in df.columns:
		df["stock"] = pd.to_numeric(df["stock"], errors="coerce")
	if "rating_average" in df.columns:
		df["rating_average"] = pd.to_numeric(df["rating_average"], errors="coerce")

	_PRODUCT_DF = df
	return _PRODUCT_DF


def _to_product_record(row: pd.Series) -> Dict[str, Any]:
	stock = int(row.get("stock", 0) or 0)
	price = float(row.get("price", 0.0) or 0.0)
	rating = float(row.get("rating_average", 0.0) or 0.0)
	return {
		"id": str(row.get("id", "")),
		"name": str(row.get("name", "")),
		"price": price,
		"stock": stock,
		"is_available": stock > 0,
		"rating": rating,
		"brand": str(row.get("brand", "")),
		"product_type": str(row.get("product_type", "")),
		"category": str(row.get("category", "")),
		"image_url": str(row.get("image_url", "")),
	}


def _to_product_record_from_search_service(item: Dict[str, Any]) -> Dict[str, Any]:
	stock = int(item.get("stock", 0) or 0)
	price = float(item.get("price", 0.0) or 0.0)
	rating = float(item.get("rating", 0.0) or 0.0)
	raw_id = str(item.get("product_id", ""))
	
	# Strip "crawled_" prefix to match integer IDs in core_book (MySQL) and Neo4j
	if raw_id.startswith("crawled_"):
		raw_id = raw_id.replace("crawled_", "", 1)
		
	return {
		"id": raw_id,
		"name": str(item.get("name", "")),
		"price": price,
		"stock": stock,
		"is_available": stock > 0,
		"rating": rating,
		"brand": str(item.get("brand", "")),
		"product_type": str(item.get("product_type", "")),
		"category": str(item.get("category", "")),
		"image_url": str(item.get("image_url", "")),
	}


def _build_search_payload(query: str, limit: int) -> Dict[str, Any]:
	return {
		"query": query,
		"filters": {},
		"sort": {"field": "relevance", "order": "desc"},
		"pagination": {"page": 1, "size": max(1, min(limit, settings.SEARCH_SERVICE_MAX_PAGE_SIZE))},
	}


def _search_products_via_service_payload(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
	if not settings.SEARCH_SERVICE_URL:
		return []

	body = json.dumps(payload).encode("utf-8")

	req = urlrequest.Request(
		settings.SEARCH_SERVICE_URL,
		data=body,
		headers={"Content-Type": "application/json"},
		method="POST",
	)

	with urlrequest.urlopen(req, timeout=settings.SEARCH_SERVICE_TIMEOUT_SECONDS) as resp:
		status = getattr(resp, "status", 200)
		if status >= 400:
			raise RuntimeError(f"search-service returned HTTP {status}")
		data = json.loads(resp.read().decode("utf-8"))

	items = data.get("items", []) if isinstance(data, dict) else []
	return [_to_product_record_from_search_service(item) for item in items]


def _search_products_via_service(query: str, limit: int) -> List[Dict[str, Any]]:
	payload = _build_search_payload(query=query, limit=limit)
	return _search_products_via_service_payload(payload)


def _search_products_from_csv(query: str, limit: int) -> List[Dict[str, Any]]:
	"""Fallback search against local CSV if search-service is unavailable."""
	df = _load_products()
	text = query.strip().lower()
	if not text:
		return []

	name_match = df["name"].str.lower().str.contains(text, na=False)
	short_match = df["short_description"].str.lower().str.contains(text, na=False)
	desc_match = df["description"].str.lower().str.contains(text, na=False)
	cat_match = df["category"].str.lower().str.contains(text, na=False) if "category" in df.columns else False
	type_match = df["product_type"].str.lower().str.contains(text, na=False) if "product_type" in df.columns else False

	candidates = df[name_match | short_match | desc_match | cat_match | type_match].copy()
	if candidates.empty:
		return []

	candidates = candidates.sort_values(by=["stock", "rating_average"], ascending=[False, False])
	rows = candidates.head(max(1, limit)).to_dict(orient="records")
	return [_to_product_record(pd.Series(item)) for item in rows]


def search_products(query: str, limit: int = 5, preferred_brand: str | None = None) -> List[Dict[str, Any]]:
	"""Search products and optionally prioritize a specific brand."""
	text = query.strip()
	if not text:
		return []

	try:
		results = _search_products_via_service(query=text, limit=limit * 2) # Fetch more to allow re-ranking
		if results:
			if preferred_brand:
				# Prioritize same brand
				top_brand = [item for item in results if item.get("brand", "").lower() == preferred_brand.lower()]
				others = [item for item in results if item.get("brand", "").lower() != preferred_brand.lower()]
				results = (top_brand + others)[:limit]
			else:
				results = results[:limit]
			return results
	except (error.URLError, TimeoutError, RuntimeError, ValueError, json.JSONDecodeError):
		pass

	results = _search_products_from_csv(query=text, limit=limit * 2)
	if results and preferred_brand:
		top_brand = [item for item in results if item.get("brand", "").lower() == preferred_brand.lower()]
		others = [item for item in results if item.get("brand", "").lower() != preferred_brand.lower()]
		results = (top_brand + others)[:limit]
	return results[:limit]


def search_products_advanced(
	query: str,
	filters: Dict[str, Any] | None = None,
	sort: Dict[str, Any] | None = None,
	pagination: Dict[str, Any] | None = None,
	limit: int = 5,
) -> List[Dict[str, Any]]:
	"""Structured search for chatbot node using search-service payload shape."""
	text = query.strip()
	if not text:
		return []

	size = max(1, min(limit, settings.SEARCH_SERVICE_MAX_PAGE_SIZE))
	paging = {"page": 1, "size": size}
	if isinstance(pagination, dict):
		if isinstance(pagination.get("page"), int) and pagination["page"] > 0:
			paging["page"] = pagination["page"]
		if isinstance(pagination.get("size"), int) and pagination["size"] > 0:
			paging["size"] = min(pagination["size"], settings.SEARCH_SERVICE_MAX_PAGE_SIZE)

	payload = {
		"query": text,
		"filters": filters or {},
		"sort": sort or {"field": "relevance", "order": "desc"},
		"pagination": paging,
	}

	try:
		results = _search_products_via_service_payload(payload)
		if results:
			return results
	except (error.URLError, TimeoutError, RuntimeError, ValueError, json.JSONDecodeError):
		pass

	fallback_limit = int(paging.get("size", limit) or limit)
	return _search_products_from_csv(query=text, limit=fallback_limit)


def format_products_for_context(products: List[Dict[str, Any]]) -> str:
	"""Format product records into compact Vietnamese context text."""
	if not products:
		return "[Không tìm thấy dữ liệu sản phẩm phù hợp trong DB]"

	lines: List[str] = []
	for idx, product in enumerate(products, start=1):
		p_id = product.get('id', '')
		p_name = product.get('name', 'Sản phẩm')
		p_price = int(product.get('price', 0))
		p_img = product.get('image_url', '')
		lines.append(f"PRODUCT_DATA: ID:[{p_id}] NAME:[{p_name}] PRICE:[{p_price}] IMAGE:[{p_img}]")
	return "\n".join(lines)


def get_user_history(user_id: str, limit: int = 5) -> List[str]:
	"""Fetch last N product IDs the user interacted with from Neo4j."""
	try:
		driver = GraphDatabase.driver(
			settings.NEO4J_URI, 
			auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
		)
		with driver.session() as session:
			result = session.run("""
				MATCH (u:User {id: $user_id})-[r]->(p:Product)
				RETURN p.id as product_id, r.timestamp as timestamp
				ORDER BY r.timestamp DESC
				LIMIT $limit
			""", {"user_id": str(user_id), "limit": limit})
			pids = [str(record["product_id"]) for record in result]
			driver.close()
			return pids
	except Exception as e:
		print(f"Error fetching user history from Neo4j: {e}")
		return []


def get_product_by_id(product_id: str) -> Dict[str, Any] | None:
	"""Fetch a single product record by ID."""
	df = _load_products()
	matches = df[df["id"].astype(str) == str(product_id)]
	if matches.empty:
		return None
	return _to_product_record(pd.Series(matches.iloc[0]))


def log_user_action(user_id: str, product_id: str, action: str, timestamp: str | None = None) -> bool:
	"""Log user action to Neo4j to update user behavior graphs in real-time."""
	import datetime
	if not timestamp:
		timestamp = datetime.datetime.now().isoformat()
	
	action = str(action).upper().replace(" ", "_")
	try:
		driver = GraphDatabase.driver(
			settings.NEO4J_URI, 
			auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
		)
		with driver.session() as session:
			# Ensure User node exists, match Product node, and merge relationship of type {action}
			session.run(f"""
				MERGE (u:User {{id: $user_id}})
				WITH u
				MATCH (p:Product {{id: $product_id}})
				MERGE (u)-[r:{action}]->(p)
				SET r.timestamp = $timestamp
			""", {
				"user_id": str(user_id),
				"product_id": str(product_id),
				"timestamp": str(timestamp)
			})
			driver.close()
			return True
	except Exception as e:
		print(f"Error logging user action to Neo4j: {e}")
		return False
