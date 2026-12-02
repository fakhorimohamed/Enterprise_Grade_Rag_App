"""Tests for LangGraph checkpointer configuration."""

from unittest.mock import MagicMock, patch
import pytest

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres import PostgresSaver

from app.agents.graph import create_checkpointer, agent_graph


def setup_function():
    """Reset the global agent_graph before each test."""
    agent_graph._graph = None


def test_build_graph_uses_provided_checkpointer():
    """build_graph should compile using the supplied checkpointer."""
    saver = MemorySaver()
    agent = agent_graph.build_graph(checkpointer=saver)
    assert agent is not None
    assert agent.checkpointer is saver


@patch("app.agents.graph.settings") # <--- ADD THIS
@patch("app.agents.graph.logfire")
@patch("app.agents.graph.ConnectionPool")
@patch("app.agents.graph.PostgresSaver")
def test_create_checkpointer_prefers_postgres(mock_pg_saver, mock_pool_cls, mock_logfire, mock_settings):
    """When Postgres is available, a PostgresSaver is built."""
    
    # Provide a fake URI so the code doesn't crash at the start
    mock_settings.POSTGRES_URI = "postgresql://user:pass@localhost/db"

    mock_pool_instance = MagicMock()
    mock_pool_cls.return_value = mock_pool_instance
    
    mock_saver_instance = MagicMock(spec=PostgresSaver)
    mock_pg_saver.return_value = mock_saver_instance
    
    # Mock the context manager for setup
    mock_setup_saver = MagicMock()
    mock_pg_saver.from_conn_string.return_value.__enter__.return_value = mock_setup_saver

    result = create_checkpointer()

    mock_pool_cls.assert_called_once()
    mock_pg_saver.assert_called_once_with(mock_pool_instance)
    assert isinstance(result, PostgresSaver)


@patch("app.agents.graph.settings") # <--- ADD THIS
@patch("app.agents.graph.logfire")
@patch("app.agents.graph.ConnectionPool")
def test_create_checkpointer_falls_back_on_pool_error(mock_pool_cls, mock_logfire, mock_settings):
    """If Postgres connection fails, fall back to MemorySaver."""
    mock_settings.POSTGRES_URI = "postgresql://user:pass@localhost/db"
    
    mock_pool_cls.side_effect = ConnectionError("DB Down")

    result = create_checkpointer()
    assert isinstance(result, MemorySaver)
    mock_logfire.warning.assert_called()


@patch("app.agents.graph.settings") # <--- ADD THIS
@patch("app.agents.graph.logfire")
@patch("app.agents.graph.ConnectionPool")
@patch("app.agents.graph.PostgresSaver")
def test_create_checkpointer_falls_back_on_setup_error(mock_pg_saver, mock_pool_cls, mock_logfire, mock_settings):
    """If Postgres setup fails, fall back to MemorySaver and close pool."""
    
    mock_settings.POSTGRES_URI = "postgresql://user:pass@localhost/db"

    mock_pool_instance = MagicMock()
    mock_pool_cls.return_value = mock_pool_instance
    
    # Ensure open/getconn work so we reach the setup step
    mock_pool_instance.open.return_value = None
    mock_pool_instance.getconn.return_value = MagicMock()

    # Fail at setup
    mock_pg_saver.from_conn_string.return_value.__enter__.side_effect = Exception("Setup Failed")

    result = create_checkpointer()

    assert isinstance(result, MemorySaver)
    mock_pool_instance.close.assert_called_once()
    mock_logfire.warning.assert_called()