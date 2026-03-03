use crate::graph::Graph;
use std::collections::HashSet;

pub fn dfs(graph: &Graph, start: usize) -> HashSet<usize> {
    let mut visited = HashSet::new();
    let mut stack = vec![start];

    while let Some(u) = stack.pop() {
        if visited.insert(u) {
            for &v in graph.neighbors(u) {
                if !visited.contains(&v) {
                    stack.push(v);
                }
            }
        }
    }

    visited
}
