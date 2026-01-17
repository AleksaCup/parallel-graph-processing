from python.graph import generate_random_graph
from python.sequential.bfs_seq import bfs
from python.sequential.dfs_seq import dfs
from python.components import connected_components_bfs


if __name__ == "__main__":
    g = generate_random_graph(1000, 2000, seed=42)

    print(len(bfs(g, 0)))
    print(len(dfs(g, 0)))
    print("Components:", connected_components_bfs(g))
