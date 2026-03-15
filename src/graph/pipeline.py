from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from src.graph.gates import gate_1, gate_2
from src.graph.nodes.deep_analyst import deep_analyst_node
from src.graph.nodes.express_analyst import express_analyst_node
from src.graph.nodes.final_reporter import final_reporter_node
from src.graph.nodes.sentiment_analyst import sentiment_analyst_node
from src.graph.state import StockState


def build_pipeline() -> CompiledStateGraph:
    """
    Собирает граф анализа акции:

        express_analyst → gate_1 → deep_analyst → gate_2 → sentiment_analyst → final_reporter
                            ↓                        ↓
                           END                      END
    """
    graph = StateGraph(StockState)

    graph.add_node("express_analyst", express_analyst_node)
    graph.add_node("deep_analyst", deep_analyst_node)
    graph.add_node("sentiment_analyst", sentiment_analyst_node)
    graph.add_node("final_reporter", final_reporter_node)

    graph.set_entry_point("express_analyst")

    graph.add_conditional_edges(
        "express_analyst",
        gate_1,
        {"continue": "deep_analyst", "reject": END},
    )
    graph.add_conditional_edges(
        "deep_analyst",
        gate_2,
        {"continue": "sentiment_analyst", "reject": END},
    )
    graph.add_edge("sentiment_analyst", "final_reporter")
    graph.add_edge("final_reporter", END)

    return graph.compile()
