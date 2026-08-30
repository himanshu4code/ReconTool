import networkx as nx
from networkx.readwrite import json_graph

from modules.correlation.entity_resolver import Entity

_IDENTIFIER_FIELDS = [
    ("emails", "email", "has_email"),
    ("usernames", "username", "has_username"),
    ("domains", "domain", "has_domain"),
]


def build_entity_graph(entities: dict[str, Entity]) -> nx.Graph:
    """Builds an entity <-> identifier graph for visualization/analysis."""
    graph = nx.Graph()

    for entity in entities.values():
        graph.add_node(
            entity.id,
            type="entity",
            label=entity.canonical_name or entity.id[:8],
        )
        for attr, node_type, relation in _IDENTIFIER_FIELDS:
            for value in getattr(entity, attr):
                node_id = f"{node_type}:{value}"
                graph.add_node(node_id, type=node_type, label=value)
                graph.add_edge(entity.id, node_id, relation=relation)

    return graph


def graph_to_json(graph: nx.Graph) -> dict:
    return json_graph.node_link_data(graph)
