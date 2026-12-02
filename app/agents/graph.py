import logfire
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
# MOVE THESE IMPORTS TO THE TOP
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool
from langgraph.graph import START, END, StateGraph

from app.agents.state import AgentState
from app.agents.nodes.planner import planner_node
from app.agents.nodes.responder import generate_node
from app.agents.nodes.retrieve_agent import retrieve_node
from app.configs.config import settings


def create_checkpointer() -> BaseCheckpointSaver:
    """
    Create a durable Postgres checkpointer for production.
    Falls back to in-memory MemorySaver only if Postgres is unreachable.
    """
    try:
        # No need to import here anymore since they are at the top
        
        pool = ConnectionPool(
            conninfo=settings.postgres_uri,
            max_size=20,
            open=False,
            timeout=10,
            num_workers=3,
            check=ConnectionPool.check_connection,
            max_idle=240,
        )
        
        pool.open()
        conn = pool.getconn()
        pool.putconn(conn)

        try:
            with PostgresSaver.from_conn_string(settings.postgres_uri) as setup_saver:
                setup_saver.setup()
        except Exception as e:
            logfire.warning(f"Postgres setup failed ({e}); falling back to MemorySaver.")
            pool.close()
            return MemorySaver()

        checkpointer = PostgresSaver(pool)
        logfire.info("Postgres checkpointer configured.")
        return checkpointer
        
    except Exception as e:
        logfire.warning(f"Postgres unavailable ({e}); falling back to MemorySaver.")
        return MemorySaver()


class AgentGraph:
    """Builds and manages the LangGraph RAG agent workflow."""

    def __init__(self):
        self._graph = None

    def build_graph(self, checkpointer: BaseCheckpointSaver | None = None) -> StateGraph:
        if self._graph is not None:
            return self._graph

        active_checkpointer = checkpointer or create_checkpointer()

        workflow = StateGraph(AgentState)
        workflow.add_node("planner", planner_node)
        workflow.add_node("retrieve", retrieve_node)
        workflow.add_node("responder", generate_node)

        def route_planner(state: AgentState) -> str:
            if state.get("current_query") == "CONVERSATIONAL":
                return "responder"
            return "retrieve"

        workflow.set_entry_point("planner")
        workflow.add_conditional_edges("planner", route_planner, {"retrieve": "retrieve", "responder": "responder"})
        workflow.add_edge("retrieve", "responder")
        workflow.add_edge("responder", END)

        self._graph = workflow.compile(checkpointer=active_checkpointer)
        return self._graph

agent_graph = AgentGraph()