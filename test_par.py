from python.graph import generate_random_graph

from python.sequential.bfs_seq import bfs
from python.sequential.dfs_seq import dfs

from python.parallel.bfs_par import bfs_parallel
from python.parallel.dfs_par import dfs_parallel
from python.components import (
    connected_components_bfs,
    connected_components_bfs_parallel,
    connected_components_dfs,
    connected_components_dfs_parallel,
)


if __name__ == "__main__":
    g = generate_random_graph(1000, 2000, seed=42)

    #bfs
    bfs_seq_res = bfs(g, 0)
    bfs_par_res = bfs_parallel(g, 0)

    print("BFS seq:", len(bfs_seq_res))
    print("BFS par:", len(bfs_par_res))

    #dfs
    start_nodes = list(range(0, 20))

    dfs_seq_res = set()
    for s in start_nodes:
        dfs_seq_res.update(dfs(g, s))

    dfs_par_res = dfs_parallel(g, start_nodes)

    print("DFS seq:", len(dfs_seq_res))
    print("DFS par:", len(dfs_par_res))

    print("CC BFS seq:", connected_components_bfs(g))
    print("CC BFS par:", connected_components_bfs_parallel(g))
    print("CC DFS seq:", connected_components_dfs(g))
    print("CC DFS par:", connected_components_dfs_parallel(g))
