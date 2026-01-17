from multiprocessing import Pool, cpu_count
from typing import Set, List
from collections import deque
from ..graph import Graph


def _expand_node(args):
    """
    Helper function for multiprocessing.
    """
    graph, node, visited = args
    neighbors = []
    for v in graph.neighbors(node):
        if v not in visited:
            neighbors.append(v)
    return neighbors


def bfs_parallel(graph: Graph, start: int, num_workers: int | None = None) -> Set[int]:
    """
    Parallel BFS using multiprocessing.
    """
    if num_workers is None:
        num_workers = cpu_count()

    visited: Set[int] = set()
    frontier: List[int] = [start]
    visited.add(start)

    with Pool(processes=num_workers) as pool:
        while frontier:
            tasks = [(graph, u, visited) for u in frontier]
            results = pool.map(_expand_node, tasks)

            next_frontier = []
            for neighbors in results:
                for v in neighbors:
                    if v not in visited:
                        visited.add(v)
                        next_frontier.append(v)

            frontier = next_frontier

    return visited
