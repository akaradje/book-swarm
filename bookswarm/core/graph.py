from langgraph.graph import END, START, StateGraph

from bookswarm.core.nodes import (
    critique_node,
    draft_parallel_node,
    export_node,
    orchestrate_node,
    outline_node,
    pyramid_merge_node,
    route_critique,
    specialist_node,
)
from bookswarm.core.state import BookState


def build_graph() -> StateGraph:
    graph = StateGraph(BookState)

    graph.add_node("orchestrate", orchestrate_node)
    graph.add_node("outline", outline_node)
    graph.add_node("draft_parallel", draft_parallel_node)
    graph.add_node("specialize", specialist_node)
    graph.add_node("critique", critique_node)
    graph.add_node("merge", pyramid_merge_node)
    graph.add_node("export", export_node)

    graph.add_edge(START, "orchestrate")
    graph.add_edge("orchestrate", "outline")
    graph.add_edge("outline", "draft_parallel")
    graph.add_edge("draft_parallel", "specialize")
    graph.add_edge("specialize", "critique")
    graph.add_conditional_edges(
        "critique",
        route_critique,
        {"retry": "draft_parallel", "pass": "merge"},
    )
    graph.add_edge("merge", "export")
    graph.add_edge("export", END)

    return graph.compile()
