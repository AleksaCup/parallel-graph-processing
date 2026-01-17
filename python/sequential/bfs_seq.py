from collections import deque
from typing import Set
from ..graph import Graph


def bfs(graph: Graph, start: int) -> Set[int]:
    """
    Sequential(iterative) BFS traversal of the graph.
    """
    visited: Set[int] = set()
    queue = deque()

    visited.add(start)
    queue.append(start)

    while queue:
        u = queue.popleft()

        for v in graph.neighbors(u):
            if v not in visited:
                visited.add(v)
                queue.append(v)

    return visited
