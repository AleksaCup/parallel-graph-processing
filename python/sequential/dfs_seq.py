from typing import Set
from ..graph import Graph


def dfs(graph: Graph, start: int) -> Set[int]:
    """
    Sequential(iterative) DFS traversal of the graph.
    """
    visited: Set[int] = set()
    stack = [start]

    while stack:
        u = stack.pop()

        if u not in visited:
            visited.add(u)
            for v in graph.neighbors(u):
                if v not in visited:
                    stack.append(v)

    return visited
