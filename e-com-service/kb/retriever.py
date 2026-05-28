"""Retriever layer with PostgreSQL pgvector backend and JSON fallback."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

try:
	import psycopg2  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
	psycopg2 = None

try:
	from langchain_google_genai import GoogleGenerativeAIEmbeddings  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
	GoogleGenerativeAIEmbeddings = None

try:
	from langchain_core.tools import tool as langchain_tool  # type: ignore[import-not-found]
	from langchain_core.prompts import PromptTemplate
except ImportError:  # pragma: no cover
	langchain_tool = None
	PromptTemplate = None

try:
	from langchain_neo4j import Neo4jGraph, GraphCypherQAChain
	from langchain_google_genai import ChatGoogleGenerativeAI
	from langchain_openai import ChatOpenAI
except ImportError:
	Neo4jGraph = None
	GraphCypherQAChain = None
	ChatGoogleGenerativeAI = None
	ChatOpenAI = None

from utils.config import settings


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EMBEDDINGS_PATH = PROJECT_ROOT / "kb" / "embeddings" / "embeddings.json"
EMBEDDING_MODEL_NAME = "models/gemini-embedding-001"


@dataclass
class RetrievalResult:
	doc_id: str
	chunk_id: str
	chunk_index: int
	text: str
	score: float
	metadata: Dict[str, Any]

	def to_dict(self) -> Dict[str, Any]:
		return {
			"doc_id": self.doc_id,
			"chunk_id": self.chunk_id,
			"chunk_index": self.chunk_index,
			"text": self.text,
			"score": self.score,
			"metadata": self.metadata,
		}


class BaseEmbeddingRetriever:
	def __init__(self, embedding_model: Any = None) -> None:
		self.embedding_model = embedding_model or self._build_embedding_model()

	@staticmethod
	def _build_embedding_model() -> Any:
		if GoogleGenerativeAIEmbeddings is None:
			raise ImportError(
				"langchain_google_genai is required for query embeddings. Install it before using retriever."
			)

		return GoogleGenerativeAIEmbeddings(
			model=EMBEDDING_MODEL_NAME,
			google_api_key=settings.GOOGLE_API_KEY or None,
		)

	def _embed_query(self, query: str) -> List[float]:
		text = query.strip()
		if not text:
			raise ValueError("Query must not be empty.")
		return self.embedding_model.embed_query(text)

	def retrieve(
		self,
		query: str,
		top_k: int = 5,
		min_score: float = 0.0,
		filters: Optional[Dict[str, Any]] = None,
	) -> List[RetrievalResult]:
		raise NotImplementedError

	def retrieve_dicts(
		self,
		query: str,
		top_k: int = 5,
		min_score: float = 0.0,
		filters: Optional[Dict[str, Any]] = None,
	) -> List[Dict[str, Any]]:
		return [
			result.to_dict()
			for result in self.retrieve(query=query, top_k=top_k, min_score=min_score, filters=filters)
		]

	def retrieve_context(
		self,
		query: str,
		top_k: int = 5,
		min_score: float = 0.0,
		filters: Optional[Dict[str, Any]] = None,
	) -> str:
		results = self.retrieve(query=query, top_k=top_k, min_score=min_score, filters=filters)
		if not results:
			return ""

		sections: List[str] = []
		for idx, result in enumerate(results, start=1):
			sections.append(
				f"[{idx}] score={result.score:.4f} doc={result.doc_id} chunk={result.chunk_index}\n{result.text}"
			)
		return "\n\n".join(sections)

	def as_note_tool(self, name: str = "kb_retriever_tool") -> Callable[..., str]:
		def _tool_fn(query: str, top_k: int = 5) -> str:
			"""Tra cứu các đoạn liên quan nhất từ kho tri thức theo câu hỏi người dùng."""
			return self.retrieve_context(query=query, top_k=top_k)

		_tool_fn.__name__ = name
		if langchain_tool is not None:
			return langchain_tool(name)(_tool_fn)
		return _tool_fn


class JsonEmbeddingRetriever(BaseEmbeddingRetriever):
	def __init__(self, embeddings_path: Optional[str | Path] = None, embedding_model: Any = None) -> None:
		super().__init__(embedding_model=embedding_model)
		self.embeddings_path = Path(embeddings_path) if embeddings_path else DEFAULT_EMBEDDINGS_PATH
		self.records = self._load_embeddings(self.embeddings_path)

	@staticmethod
	def _load_embeddings(path: Path) -> List[Dict[str, Any]]:
		if not path.exists():
			raise FileNotFoundError(f"Embeddings file not found: {path}. Run kb/build_kb.py first.")
		with path.open("r", encoding="utf-8") as file:
			data = json.load(file)
		if not isinstance(data, list):
			raise ValueError("Embeddings JSON must be a list of records.")

		valid_records = [item for item in data if isinstance(item, dict) and "embedding" in item and "text" in item]
		if not valid_records:
			raise ValueError("No valid embedding records found in JSON file.")
		return valid_records

	@staticmethod
	def _cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
		if len(vec_a) != len(vec_b) or not vec_a:
			return 0.0
		dot = sum(a * b for a, b in zip(vec_a, vec_b))
		norm_a = math.sqrt(sum(a * a for a in vec_a))
		norm_b = math.sqrt(sum(b * b for b in vec_b))
		denominator = norm_a * norm_b
		return (dot / denominator) if denominator else 0.0

	@staticmethod
	def _match_filters(metadata: Dict[str, Any], filters: Optional[Dict[str, Any]]) -> bool:
		if not filters:
			return True
		for key, expected in filters.items():
			if metadata.get(key) != expected:
				return False
		return True

	def retrieve(
		self,
		query: str,
		top_k: int = 5,
		min_score: float = 0.0,
		filters: Optional[Dict[str, Any]] = None,
	) -> List[RetrievalResult]:
		query_vector = self._embed_query(query)
		scored: List[RetrievalResult] = []

		for record in self.records:
			embedding = record.get("embedding")
			if not isinstance(embedding, list):
				continue
			metadata = record.get("metadata", {}) if isinstance(record.get("metadata", {}), dict) else {}
			if not self._match_filters(metadata, filters):
				continue

			score = self._cosine_similarity(query_vector, embedding)
			if score < min_score:
				continue

			scored.append(
				RetrievalResult(
					doc_id=str(record.get("doc_id", "")),
					chunk_id=str(record.get("chunk_id", "")),
					chunk_index=int(record.get("chunk_index", 0)),
					text=str(record.get("text", "")),
					score=float(score),
					metadata=metadata,
				)
			)

		scored.sort(key=lambda item: item.score, reverse=True)
		return scored[: max(1, top_k)]


class PostgresEmbeddingRetriever(BaseEmbeddingRetriever):
	def __init__(self, embedding_model: Any = None) -> None:
		if not settings.POSTGRES_URL:
			raise ValueError("POSTGRES_URL is required for PostgreSQL retriever.")
		if psycopg2 is None:
			raise ImportError("psycopg2-binary is required for PostgreSQL retriever.")

		super().__init__(embedding_model=embedding_model)
		self.postgres_url = settings.POSTGRES_URL
		self.table_name = settings.KB_VECTOR_TABLE

	@staticmethod
	def _to_vector_literal(vector: List[float]) -> str:
		return "[" + ",".join(str(float(value)) for value in vector) + "]"

	def retrieve(
		self,
		query: str,
		top_k: int = 5,
		min_score: float = 0.0,
		filters: Optional[Dict[str, Any]] = None,
	) -> List[RetrievalResult]:
		query_vector = self._embed_query(query)
		vector_literal = self._to_vector_literal(query_vector)

		where_clauses = ["1=1"]
		params: List[Any] = [vector_literal]

		if filters:
			for key, value in filters.items():
				where_clauses.append("metadata ->> %s = %s")
				params.extend([key, str(value)])

		where_sql = " AND ".join(where_clauses)
		sql_query = f"""
			SELECT
				doc_id,
				chunk_id,
				chunk_index,
				content,
				metadata,
				1 - (embedding <=> %s::vector) AS score
			FROM {self.table_name}
			WHERE {where_sql}
			ORDER BY embedding <=> %s::vector
			LIMIT %s;
		"""

		params.append(vector_literal)
		params.append(max(1, top_k))

		results: List[RetrievalResult] = []
		with psycopg2.connect(self.postgres_url) as connection:
			with connection.cursor() as cursor:
				cursor.execute(sql_query, params)
				for row in cursor.fetchall():
					score = float(row[5])
					if score < min_score:
						continue
					metadata = row[4] if isinstance(row[4], dict) else {}
					results.append(
						RetrievalResult(
							doc_id=str(row[0]),
							chunk_id=str(row[1]),
							chunk_index=int(row[2]),
							text=str(row[3]),
							score=score,
							metadata=metadata,
						)
					)
		return results


class Neo4jGraphRetriever(BaseEmbeddingRetriever):
	def __init__(self, embedding_model: Any = None) -> None:
		if Neo4jGraph is None or GraphCypherQAChain is None:
			raise ImportError("langchain-neo4j is required for Neo4j retriever.")
		
		# Skip base build_embedding_model if not needed, but keep it for compatibility
		self.embedding_model = embedding_model
		self.graph = Neo4jGraph(
			url=settings.NEO4J_URI,
			username=settings.NEO4J_USER,
			password=settings.NEO4J_PASSWORD
		)
		# Choose LLM based on available keys
		if ChatOpenAI and settings.OPENAI_API_KEY:
			self.llm = ChatOpenAI(
				model=settings.OPENAI_MODEL or "gpt-4o",
				api_key=settings.OPENAI_API_KEY,
				temperature=0
			)
		elif ChatGoogleGenerativeAI and settings.GOOGLE_API_KEY:
			self.llm = ChatGoogleGenerativeAI(
				model=settings.GOOGLE_MODEL or "gemini-1.5-flash", 
				google_api_key=settings.GOOGLE_API_KEY,
				temperature=0
			)
		else:
			raise ValueError("No valid LLM key found. Please provide either OPENAI_API_KEY or GOOGLE_API_KEY.")

		cypher_prompt = None
		if PromptTemplate:
			CYPHER_GENERATION_TEMPLATE = """Task:Generate Cypher statement to query a graph database.
Instructions:
Use only the provided relationship types and properties in the schema.
Do not use any other relationship types or properties that are not provided.
Schema:
{schema}
Note: Do not include any explanations or apology in your response.
Do not respond with any explanation that you cannot analyze the query.
Just respond with the Cypher statement and nothing else.
CRITICAL INSTRUCTION: Whenever you return a Product node (p:Product), you MUST ALWAYS explicitly include p.id and p.image_url in your RETURN clause (e.g., RETURN p.id, p.name, p.price, p.image_url)!

The question is:
{question}"""
			cypher_prompt = PromptTemplate(
				input_variables=["schema", "question"], template=CYPHER_GENERATION_TEMPLATE
			)

		self.chain = GraphCypherQAChain.from_llm(
			self.llm, 
			graph=self.graph, 
			verbose=True,
			cypher_prompt=cypher_prompt,
			return_direct=True,
			allow_dangerous_requests=True
		)

	def retrieve(
		self,
		query: str,
		top_k: int = 5,
		min_score: float = 0.0,
		filters: Optional[Dict[str, Any]] = None,
	) -> List[RetrievalResult]:
		# Dummy for interface compatibility
		return []

	def retrieve_context(
		self,
		query: str,
		top_k: int = 5,
		min_score: float = 0.0,
		filters: Optional[Dict[str, Any]] = None,
	) -> str:
		try:
			response = self.chain.invoke({"query": query})
			# When return_direct=True, response['result'] is a list of records (dicts)
			results = response.get("result", [])
			if not results or not isinstance(results, list):
				return "Không tìm thấy thông tin phù hợp trong đồ thị tri thức."
			
			lines = []
			for idx, item in enumerate(results[:top_k], start=1):
				# GraphCypherQAChain returns records with keys like 'p.id', 'p.name', etc. 
				# or whatever the Cypher RETURN clause specified.
				p_id = item.get("p.id") or item.get("id") or ""
				p_name = item.get("p.name") or item.get("name") or "Sản phẩm"
				p_price = item.get("p.price") or item.get("price") or 0
				p_img = item.get("p.image_url") or item.get("image_url") or ""
				
				lines.append(f"PRODUCT_DATA: ID:[{p_id}] NAME:[{p_name}] PRICE:[{p_price}] IMAGE:[{p_img}]")
			
			return "\n".join(lines)
		except Exception as e:
			return f"[Neo4j Error] {str(e)}"


def create_retriever(
	embeddings_path: Optional[str | Path] = None,
	embedding_model: Any = None,
	backend: Optional[str] = None,
) -> BaseEmbeddingRetriever:
	selected_backend = (backend or settings.KB_RETRIEVER_BACKEND or "postgres").lower().strip()

	if selected_backend == "postgres":
		return PostgresEmbeddingRetriever(embedding_model=embedding_model)
	if selected_backend == "neo4j":
		return Neo4jGraphRetriever(embedding_model=embedding_model)
	return JsonEmbeddingRetriever(embeddings_path=embeddings_path, embedding_model=embedding_model)


def create_langgraph_retriever_tool(
	embeddings_path: Optional[str | Path] = None,
	name: str = "kb_retriever_tool",
	backend: Optional[str] = None,
) -> Callable[..., str]:
	retriever = create_retriever(embeddings_path=embeddings_path, backend=backend)
	return retriever.as_note_tool(name=name)
