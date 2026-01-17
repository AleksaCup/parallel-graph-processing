from python.graph import Graph
from python.sequential.bfs_seq import bfs
from python.sequential.dfs_seq import dfs


def connected_components_bfs(graph: Graph):
    visited = set()
    components = 0

    for node in graph.nodes():
        if node not in visited:
            reached = bfs(graph, node)
            visited.update(reached)
            components += 1

    return components


def connected_components_dfs(graph: Graph):
    visited = set()
    components = 0

    for node in graph.nodes():
        if node not in visited:
            reached = dfs(graph, node)
            visited.update(reached)
            components += 1

    return components
