from python.graph import Graph
from python.parallel.bfs_par import bfs_parallel
from python.parallel.dfs_par import dfs_parallel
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


def connected_components_bfs_parallel(graph: Graph, num_workers: int | None = None):
    visited = set()
    components = 0

    for node in graph.nodes():
        if node not in visited:
            reached = bfs_parallel(graph, node, num_workers=num_workers)
            visited.update(reached)
            components += 1

    return components


def connected_components_dfs_parallel(graph: Graph, num_workers: int | None = None):
    visited = set()
    components = 0

    for node in graph.nodes():
        if node not in visited:
            reached = dfs_parallel(graph, [node], num_workers=num_workers)
            visited.update(reached)
            components += 1

    return components
