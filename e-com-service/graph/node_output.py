"""Output node for generating final response using LLM."""

import logging
import time

try:
	from langchain_core.messages import HumanMessage  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
	HumanMessage = None

try:
	from langchain_google_genai import ChatGoogleGenerativeAI
	from langchain_openai import ChatOpenAI
except ImportError:  # pragma: no cover
	ChatGoogleGenerativeAI = None
	ChatOpenAI = None

from utils.config import settings
from graph.types import ChatState


logger = logging.getLogger(__name__)


def node_output(state: ChatState) -> ChatState:
	"""
	Generate final response using LLM with context from RAG/DB.
	Uses Google Generative AI (Gemini) for answer generation.
	"""
	started = time.perf_counter()
	query = state.get("query", "")
	intent = str(state.get("detected_intent", "") or "")
	rag_context = state.get("rag_results")
	db_results = state.get("db_results", {}) or {}
	db_context = db_results.get("context", "") if isinstance(db_results, dict) else ""

	if intent == "db":
		context = db_context or rag_context or ""
		context_source = "db"
	elif intent == "combine":
		context = rag_context or db_context or ""
		context_source = "combine"
	else:
		context = rag_context or db_context or ""
		context_source = "rag"

	if context is None:
		context = ""
	context_text = str(context)
	reasoning = state.get("reasoning", "")
	logger.info(
		"[node_output] start | query=%s | intent=%s | context_source=%s | context_len=%d",
		str(query)[:120],
		intent,
		context_source,
		len(context_text),
	)
	logger.info(
		"[node_output] input | query_len=%d | reasoning_len=%d | context_preview=%s",
		len(str(query or "")),
		len(str(reasoning or "")),
		context_text[:160],
	)
	
	try:
		use_openai = ChatOpenAI is not None and settings.OPENAI_API_KEY
		use_google = ChatGoogleGenerativeAI is not None and settings.GOOGLE_API_KEY

		if not (use_openai or use_google):
			import re
			logger.warning("[node_output] missing API keys for both providers, using mock rule-based response")
			
			# Fallback rule-based mock
			products = []
			for match in re.finditer(r'PRODUCT_DATA:.*?ID:\[(.*?)\].*?NAME:\[(.*?)\].*?PRICE:\[(.*?)\].*?IMAGE:\[(.*?)\]', context_text, re.DOTALL):
				pid = match.group(1).strip()
				name = match.group(2).strip()
				price = match.group(3).strip()
				image = match.group(4).strip()
				products.append(f"[PRODUCT:{pid}|{name}|{price}|{image}]")
				
			if products:
				mock_reply = "Chào bạn! Đây là một số sản phẩm phù hợp với yêu cầu của bạn:\n" + "\n".join(products)
			else:
				mock_reply = "Chào bạn! Rất tiếc hiện tại mình không tìm thấy sản phẩm nào phù hợp trong cửa hàng. Bạn có thể thử tìm với từ khóa khác nhé."
			
			state["response"] = mock_reply
			state["reasoning"] += "\n✓ Generated fallback rule-based response"
			logger.info("[node_output] end | elapsed=%.3fs", time.perf_counter() - started)
			return state
		
		# Initialize LLM
		if use_openai:
			llm = ChatOpenAI(
				model=settings.OPENAI_MODEL or "gpt-4o",
				api_key=settings.OPENAI_API_KEY,
				temperature=0,
			)
		else:
			llm = ChatGoogleGenerativeAI(
				model=settings.GOOGLE_MODEL or "gemini-1.5-flash",
				google_api_key=settings.GOOGLE_API_KEY,
				temperature=0,
			)
		
		# Build prompt with context
		system_prompt = """Bạn là trợ lý tư vấn sản phẩm cho hệ thống thương mại điện tử.
        Hãy trả lời hoàn toàn bằng tiếng Việt, chuyên nghiệp, thân thiện, ngắn gọn và thực tế.
        Khéo léo sử dụng các thông tin sản phẩm được cung cấp trong ngữ cảnh để gợi ý cho khách hàng.
        KHI GỢI Ý SẢN PHẨM: TUYỆT ĐỐI KHÔNG dùng link markdown bình thường. HÃY LUÔN LUÔN sử dụng CÚ PHÁP ĐẶC BIỆT: `[PRODUCT:id|name|price|image_url]` cho mỗi sản phẩm bạn giới thiệu để hệ thống hiển thị ảnh sản phẩm và nút xem chi tiết trực tiếp cho khách hàng. 
        Đọc kỹ dữ liệu có tiền tố `PRODUCT_DATA:` trong ngữ cảnh. Trích xuất chính xác giá trị nằm bên trong ngoặc vuông `[...]` của các trường `ID:[...]`, `NAME:[...]`, `PRICE:[...]`, `IMAGE:[...]` và đưa vào cú pháp, ví dụ: `[PRODUCT:51|Samsung Galaxy A57|10990000|https://salt...jpg]`. Nếu một trường thông tin bị thiếu, hãy để trống giữa các dấu ngăn cách (ví dụ `[PRODUCT:51|Samsung Galaxy A57|10990000|]`).
        Nếu ngữ cảnh không đủ, hãy nói rõ phần nào chưa chắc chắn thay vì bịa ra thông tin.
        QUAN TRỌNG: TUYỆT ĐỐI KHÔNG nhắc tới nội dung bên trong của hệ thống (như JSON, CSDL, lý do định tuyến, 'theo phân tích', 'theo dữ liệu hệ thống'), không giải thích quy trình suy luận."""
		
		user_prompt = f"""Câu hỏi của khách hàng: {query}

        Ngữ cảnh:
		{context_text if context_text else '[Không có ngữ cảnh]'}

        Hãy trả lời khách hàng chuyên nghiệp, không để lộ thông tin hệ thống."""
		
		# Generate response
		messages = [
			HumanMessage(content=f"{system_prompt}\n\n{user_prompt}")
			if HumanMessage else None
		]
		
		if messages[0] is None:
			state["response"] = "[Error] LangChain message types not available"
			logger.warning("[node_output] message type unavailable")
		else:
			llm_started = time.perf_counter()
			response = llm.invoke(messages)
			state["response"] = response.content if hasattr(response, 'content') else str(response)
			state["reasoning"] += "\n✓ Generated response with LLM"
			logger.info(
				"[node_output] generated | llm_elapsed=%.3fs | response_len=%d | response_preview=%s",
				time.perf_counter() - llm_started,
				len(str(state.get("response", ""))),
				str(state.get("response", ""))[:160],
			)
		
	except Exception as e:
		state["response"] = f"[Error] {str(e)}"
		state["reasoning"] += f"\n✗ LLM error: {str(e)}"
		logger.exception("[node_output] llm error | error=%s", e)
	
	logger.info("[node_output] end | elapsed=%.3fs", time.perf_counter() - started)
	return state
