import random
from collections import defaultdict
from typing import Dict, List


class Graph:
    def __init__(self, directed: bool = False):
        self.adj: Dict[int, List[int]] = defaultdict(list)
        self.directed = directed

    def add_edge(self, u: int, v: int):
        self.adj[u].append(v)
        if not self.directed:
            self.adj[v].append(u)

    def nodes(self):
        return list(self.adj.keys())

    def neighbors(self, u: int):
        return self.adj[u]

    def __len__(self):
        return len(self.adj)


def generate_random_graph(num_nodes: int, num_edges: int, directed: bool = False, seed: int | None = None):
    """
    Generates a random graph with the given number of nodes and edges.
    """
    if seed is not None:
        random.seed(seed)

    graph = Graph(directed=directed)

    for i in range(num_nodes):
        graph.adj[i]

    added_edges = 0
    while added_edges < num_edges:
        u = random.randint(0, num_nodes - 1)
        v = random.randint(0, num_nodes - 1)

        if u != v:
            graph.add_edge(u, v)
            added_edges += 1

    return graph
