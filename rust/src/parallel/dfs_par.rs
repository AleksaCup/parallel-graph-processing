use std::collections::HashSet;
use std::sync::{Arc, Mutex};
use std::thread;

use crate::graph::Graph;

pub fn dfs_parallel(
    graph: Arc<Graph>,
    start_nodes: Vec<usize>,
    num_threads: usize,
) -> HashSet<usize> {
    let visited = Arc::new(Mutex::new(HashSet::new()));
    let chunk_size = (start_nodes.len() / num_threads).max(1);

    let mut handles = Vec::new();

    for chunk in start_nodes.chunks(chunk_size) {
        let graph = Arc::clone(&graph);
        let visited = Arc::clone(&visited);
        let local_starts = chunk.to_vec();

        let handle = thread::spawn(move || {
            let mut stack = Vec::new();

            for s in local_starts {
                stack.push(s);
            }

            while let Some(u) = stack.pop() {
                let mut visited_guard = visited.lock().unwrap();
                if visited_guard.insert(u) {
                    drop(visited_guard);
                    for &v in graph.neighbors(u) {
                        stack.push(v);
                    }
                }
            }
        });

        handles.push(handle);
    }

    for h in handles {
        h.join().unwrap();
    }

    Arc::try_unwrap(visited).unwrap().into_inner().unwrap()
}
