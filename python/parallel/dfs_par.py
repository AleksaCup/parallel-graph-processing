from multiprocessing import Pool, cpu_count
from typing import Set, List
from ..graph import Graph


def _dfs_worker(args):
    """
    Sequential DFS on a subgraph that runs in a process.
    """
    graph, start, visited_global = args

    stack = [start]
    visited_local = set()

    while stack:
        u = stack.pop()
        if u not in visited_global and u not in visited_local:
            visited_local.add(u)
            for v in graph.neighbors(u):
                if v not in visited_global:
                    stack.append(v)

    return visited_local


def dfs_parallel(graph: Graph, start_nodes: List[int], num_workers: int | None = None) -> Set[int]:
    """
    Parallel DFS that runs DFS from multiple start nodes in parallel.
    """
    if num_workers is None:
        num_workers = cpu_count()

    visited_global: Set[int] = set()

    with Pool(processes=num_workers) as pool:
        tasks = [(graph, s, visited_global) for s in start_nodes]
        results = pool.map(_dfs_worker, tasks)

        for part in results:
            visited_global.update(part)

    return visited_global
