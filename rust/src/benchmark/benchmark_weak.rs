use std::collections::HashSet;
use std::path::PathBuf;
use std::sync::Arc;
use std::time::Instant;

use crate::graph::Graph;
use crate::parallel::bfs_par::bfs_parallel;
use crate::parallel::dfs_par::dfs_parallel;
use crate::sequential::bfs_seq::bfs;
use crate::sequential::dfs_seq::dfs;

use super::common::{CORES, RUNS, mean, outlier_flags_iqr, stddev_sample, write_csv_with_header};

struct Lcg {
    state: u64,
}

impl Lcg {
    fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    fn next_u32(&mut self) -> u32 {
        self.state = self.state.wrapping_mul(6364136223846793005).wrapping_add(1);
        (self.state >> 32) as u32
    }

    fn gen_range(&mut self, upper: usize) -> usize {
        (self.next_u32() as usize) % upper
    }
}

fn build_random_graph(num_nodes: usize, num_edges: usize, seed: u64) -> Graph {
    let mut g = Graph::new();
    for i in 0..num_nodes {
        g.adj.entry(i).or_default();
    }

    let mut rng = Lcg::new(seed);
    let mut added_edges = 0usize;
    while added_edges < num_edges {
        let u = rng.gen_range(num_nodes);
        let v = rng.gen_range(num_nodes);
        if u != v {
            g.add_edge(u, v);
            added_edges += 1;
        }
    }
    g
}

fn results_path() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("data/results/rust_weak.csv")
}

fn dfs_multi_start_seq(graph: &Graph, start_nodes: &[usize]) -> HashSet<usize> {
    let mut visited = HashSet::new();
    for &s in start_nodes {
        if !visited.contains(&s) {
            visited.extend(dfs(graph, s));
        }
    }
    visited
}

fn push_rows(
    rows: &mut Vec<String>,
    algorithm: &str,
    version: &str,
    cores: usize,
    times: &[f64],
    nodes: usize,
    edges: usize,
    starts: usize,
) {
    let avg = mean(times);
    let sd = stddev_sample(times);
    let outlier_flags = outlier_flags_iqr(times);
    let outlier_count = outlier_flags.iter().filter(|&&x| x).count();

    for (idx, (dt, is_outlier)) in times.iter().zip(outlier_flags.iter()).enumerate() {
        rows.push(format!(
            "rust,weak,{},{},{},{},{:.9},0,0,{},0,{},{},{}",
            algorithm,
            version,
            cores,
            idx + 1,
            dt,
            if *is_outlier { 1 } else { 0 },
            nodes,
            edges,
            starts
        ));
    }

    rows.push(format!(
        "rust,weak,{},{},{},summary,0,{:.9},{:.9},0,{},{},{},{}",
        algorithm, version, cores, avg, sd, outlier_count, nodes, edges, starts
    ));
}

pub fn run() {
    let results_file = results_path();
    let header = "language,scaling,algorithm,version,cores,run,time,avg_time,std_dev,is_outlier,outlier_count,nodes,edges,starts";

    let base_nodes = 25_000usize;
    let base_edges = 75_000usize;
    let base_starts = 40usize;

    let mut rows: Vec<String> = Vec::new();

    for &c in &CORES {
        // weak: problem increases with cores
        let nodes = base_nodes * c;
        let edges = base_edges * c;
        let starts = base_starts * c;

        let graph = Arc::new(build_random_graph(nodes, edges, 42));
        let start_nodes: Vec<usize> = (0..starts).collect();

        // seq just for 1 core
        if c == 1 {
            // BFS seq
            {
                let mut times: Vec<f64> = Vec::with_capacity(RUNS);
                for _ in 0..RUNS {
                    let t0 = Instant::now();
                    let _ = bfs(&graph, 0);
                    times.push(t0.elapsed().as_secs_f64());
                }
                push_rows(
                    &mut rows,
                    "bfs",
                    "sequential",
                    1,
                    &times,
                    nodes,
                    edges,
                    starts,
                );
            }

            // DFS seq
            {
                let mut times: Vec<f64> = Vec::with_capacity(RUNS);
                for _ in 0..RUNS {
                    let t0 = Instant::now();
                    let _ = dfs_multi_start_seq(&graph, &start_nodes);
                    times.push(t0.elapsed().as_secs_f64());
                }
                push_rows(
                    &mut rows,
                    "dfs",
                    "sequential",
                    1,
                    &times,
                    nodes,
                    edges,
                    starts,
                );
            }
        }

        // PAR for all cores
        // BFS par
        {
            let mut times: Vec<f64> = Vec::with_capacity(RUNS);
            for _ in 0..RUNS {
                let t0 = Instant::now();
                let _ = bfs_parallel(Arc::clone(&graph), 0, c);
                times.push(t0.elapsed().as_secs_f64());
            }
            push_rows(
                &mut rows, "bfs", "parallel", c, &times, nodes, edges, starts,
            );
        }

        // DFS par
        {
            let mut times: Vec<f64> = Vec::with_capacity(RUNS);
            for _ in 0..RUNS {
                let t0 = Instant::now();
                let _ = dfs_parallel(Arc::clone(&graph), start_nodes.clone(), c);
                times.push(t0.elapsed().as_secs_f64());
            }
            push_rows(
                &mut rows, "dfs", "parallel", c, &times, nodes, edges, starts,
            );
        }
    }

    write_csv_with_header(&results_file, header, &rows);
    println!("Rust WEAK benchmark saved to {}", results_file.display());
}
