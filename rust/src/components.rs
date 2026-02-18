use std::collections::{HashSet, VecDeque};
use std::sync::{Arc, Mutex};
use std::thread;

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

fn bfs_component_from(graph: &Graph, start: usize, visited: &Arc<Mutex<HashSet<usize>>>) -> bool {
    {
        let mut global = visited.lock().unwrap();
        if !global.insert(start) {
            return false;
        }
    }

    let mut q = VecDeque::new();
    q.push_back(start);

    while let Some(node) = q.pop_front() {
        for &next in graph.neighbors(node) {
            let mut global = visited.lock().unwrap();
            if global.insert(next) {
                q.push_back(next);
            }
        }
    }

    true
}

fn dfs_component_from(graph: &Graph, start: usize, visited: &Arc<Mutex<HashSet<usize>>>) -> bool {
    {
        let mut global = visited.lock().unwrap();
        if !global.insert(start) {
            return false;
        }
    }

    let mut stack = vec![start];
    while let Some(node) = stack.pop() {
        for &next in graph.neighbors(node) {
            let mut global = visited.lock().unwrap();
            if global.insert(next) {
                stack.push(next);
            }
        }
    }

    true
}

pub fn connected_components_bfs_parallel(graph: Arc<Graph>, num_threads: usize) -> usize {
    let nodes = graph.nodes();
    if nodes.is_empty() {
        return 0;
    }

    let visited = Arc::new(Mutex::new(HashSet::new()));
    let components = Arc::new(Mutex::new(0usize));

    let chunk_size = (nodes.len() / num_threads.max(1)).max(1);
    let mut handles = Vec::new();

    for chunk in nodes.chunks(chunk_size) {
        let graph = Arc::clone(&graph);
        let visited = Arc::clone(&visited);
        let components = Arc::clone(&components);
        let chunk_nodes = chunk.to_vec();

        let handle = thread::spawn(move || {
            for node in chunk_nodes {
                if bfs_component_from(&graph, node, &visited) {
                    let mut c = components.lock().unwrap();
                    *c += 1;
                }
            }
        });

        handles.push(handle);
    }

    for h in handles {
        h.join().unwrap();
    }

    *components.lock().unwrap()
}

pub fn connected_components_dfs_parallel(graph: Arc<Graph>, num_threads: usize) -> usize {
    let nodes = graph.nodes();
    if nodes.is_empty() {
        return 0;
    }

    let visited = Arc::new(Mutex::new(HashSet::new()));
    let components = Arc::new(Mutex::new(0usize));

    let chunk_size = (nodes.len() / num_threads.max(1)).max(1);
    let mut handles = Vec::new();

    for chunk in nodes.chunks(chunk_size) {
        let graph = Arc::clone(&graph);
        let visited = Arc::clone(&visited);
        let components = Arc::clone(&components);
        let chunk_nodes = chunk.to_vec();

        let handle = thread::spawn(move || {
            for node in chunk_nodes {
                if dfs_component_from(&graph, node, &visited) {
                    let mut c = components.lock().unwrap();
                    *c += 1;
                }
            }
        });

        handles.push(handle);
    }

    for h in handles {
        h.join().unwrap();
    }

    *components.lock().unwrap()
}

#[allow(dead_code)]
pub fn _connected_components_bfs_parallel_via_traversal(
    graph: Arc<Graph>,
    num_threads: usize,
) -> usize {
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

#[allow(dead_code)]
pub fn _connected_components_dfs_parallel_via_traversal(
    graph: Arc<Graph>,
    num_threads: usize,
) -> usize {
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
