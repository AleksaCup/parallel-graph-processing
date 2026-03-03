use std::collections::HashSet;
use std::sync::Arc;

use crate::graph::Graph;
use crate::parallel::bfs_par::bfs_parallel;
use crate::parallel::dfs_par::dfs_parallel;
use crate::sequential::bfs_seq::bfs;
use crate::sequential::dfs_seq::dfs;

pub fn connected_components_bfs_seq(graph: &Graph) -> usize {
    let mut visited = HashSet::new();
    let mut components = 0;

    for node in graph.nodes() {
        if !visited.contains(&node) {
            let reached = bfs(graph, node);
            visited.extend(reached);
            components += 1;
        }
    }

    components
}

pub fn connected_components_dfs_seq(graph: &Graph) -> usize {
    let mut visited = HashSet::new();
    let mut components = 0;

    for node in graph.nodes() {
        if !visited.contains(&node) {
            let reached = dfs(graph, node);
            visited.extend(reached);
            components += 1;
        }
    }

    components
}

pub fn connected_components_bfs_parallel(graph: Arc<Graph>, num_threads: usize) -> usize {
    let mut visited = HashSet::new();
    let mut count = 0usize;

    for node in graph.nodes() {
        if !visited.contains(&node) {
            let reached = bfs_parallel(Arc::clone(&graph), node, num_threads);
            visited.extend(reached);
            count += 1;
        }
    }

    count
}

pub fn connected_components_dfs_parallel(graph: Arc<Graph>, num_threads: usize) -> usize {
    let mut visited = HashSet::new();
    let mut count = 0usize;

    for node in graph.nodes() {
        if !visited.contains(&node) {
            let reached = dfs_parallel(Arc::clone(&graph), vec![node], num_threads);
            visited.extend(reached);
            count += 1;
        }
    }

    count
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_graph() -> Arc<Graph> {
        let mut g = Graph::new();
        g.add_edge(0, 1);
        g.add_edge(1, 2);
        g.add_edge(3, 4);
        Arc::new(g)
    }

    #[test]
    fn bfs_components_parallel_matches_sequential() {
        let g = sample_graph();
        let seq = connected_components_bfs_seq(&g);
        let par = connected_components_bfs_parallel(Arc::clone(&g), 4);
        assert_eq!(seq, par);
    }

    #[test]
    fn dfs_components_parallel_matches_sequential() {
        let g = sample_graph();
        let seq = connected_components_dfs_seq(&g);
        let par = connected_components_dfs_parallel(Arc::clone(&g), 4);
        assert_eq!(seq, par);
    }
}
