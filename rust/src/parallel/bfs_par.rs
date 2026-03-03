use std::collections::{HashSet, VecDeque};
use std::sync::{Arc, Mutex};
use std::thread;

use crate::graph::Graph;

pub fn bfs_parallel(graph: Arc<Graph>, start: usize, num_threads: usize) -> HashSet<usize> {
    let visited = Arc::new(Mutex::new(HashSet::new()));
    let mut frontier = VecDeque::new();

    visited.lock().unwrap().insert(start);
    frontier.push_back(start);

    while !frontier.is_empty() {
        let mut handles = Vec::new();
        let chunk_size = (frontier.len() / num_threads).max(1);

        for chunk in frontier.drain(..).collect::<Vec<_>>().chunks(chunk_size) {
            let graph = Arc::clone(&graph);
            let visited = Arc::clone(&visited);
            let local_frontier = chunk.to_vec();

            let handle = thread::spawn(move || {
                let mut next = Vec::new();

                for u in local_frontier {
                    for &v in graph.neighbors(u) {
                        let inserted = {
                            let mut visited_guard = visited.lock().unwrap();
                            visited_guard.insert(v)
                        };
                        if inserted {
                            next.push(v);
                        }
                    }
                }
                next
            });

            handles.push(handle);
        }

        for h in handles {
            for v in h.join().unwrap() {
                frontier.push_back(v);
            }
        }
    }

    Arc::try_unwrap(visited).unwrap().into_inner().unwrap()
}
