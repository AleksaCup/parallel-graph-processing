use std::collections::HashSet;
use crate::graph::Graph;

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
