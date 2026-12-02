"""Tests for retry-with-backoff behavior on external service calls."""

from unittest.mock import MagicMock, patch

from app.services.retrieval.qdrant_service import retrieve_service
from app.services.retrieval.ranking_service import rerank_service


def test_qdrant_search_retries_then_returns_empty():
    """Qdrant search should retry transient failures and finally return []."""
    with (
        patch.object(retrieve_service, "client") as mock_client,
        patch("app.core.embedding.embedding.embed_query") as mock_embed,
    ):
        mock_embed.return_value = [0.0] * 10
        mock_client.query_points.side_effect = RuntimeError("transient")

        results = retrieve_service.search_enterprise_knowledge("test query", limit=1)

        assert results == []
        # Tenacity default: initial call + 2 retries = 3 attempts
        assert mock_client.query_points.call_count == 3


def test_rerank_retries_then_falls_back():
    """Reranker should retry transient failures and fall back to input order."""
    docs = ["doc one", "doc two", "doc three"]
        
    with patch.object(rerank_service, "session") as mock_session:
        # 3. Create a mock response that FAILS
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = Exception("API Timeout")
            
        mock_session.post.return_value = mock_response
        results = rerank_service.rank("query", docs, top_n=2)
        assert results == docs[:2]
        assert mock_session.post.call_count == 3
