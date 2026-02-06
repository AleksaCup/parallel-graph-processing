use std::sync::Arc;
use std::time::Instant;

use crate::graph::Graph;
use crate::sequential::bfs_seq::bfs;
use crate::sequential::dfs_seq::dfs;
use crate::parallel::bfs_par::bfs_parallel;
use crate::parallel::dfs_par::dfs_parallel;

use super::common::{CORES, RUNS, append_csv_with_header, mean, stddev_sample};

fn build_graph(num_nodes: usize, degree: usize) -> Graph {
    let mut g = Graph::new();
    for i in 0..num_nodes {
        for d in 1..=degree {
            let j = (i + d) % num_nodes;
            g.add_edge(i, j);
        }
    }
    g
}

pub fn run() {
    let results_file = "data/results/rust_weak.csv";
    let header = "language,scaling,algorithm,version,cores,run,time,avg_time,std_dev,nodes,degree,starts";

    let base_nodes = 20_000usize;
    let degree = 6usize;
    let base_starts = 25usize;

    let mut rows: Vec<String> = Vec::new();

    for &c in &CORES {
        //weak: problem increases with cores
        let nodes = base_nodes * c;
        let starts = base_starts * c;

        let graph = Arc::new(build_graph(nodes, degree));
        let start_nodes: Vec<usize> = (0..starts).collect();

        //seq just for 1 core
        if c == 1 {
            //BFS seq
            let mut times: Vec<f64> = Vec::with_capacity(RUNS);
            for r in 1..=RUNS {
                let t0 = Instant::now();
                let _ = bfs(&graph, 0);
                let dt = t0.elapsed().as_secs_f64();
                times.push(dt);
                rows.push(format!("rust,weak,bfs,sequential,1,{},{:.9},0,0,{},{},{}", r, dt, nodes, degree, starts));
            }
            let avg = mean(&times);
            let sd = stddev_sample(&times);
            rows.push(format!("rust,weak,bfs,sequential,1,summary,0,{:.9},{:.9},{},{},{}", avg, sd, nodes, degree, starts));

            //DFS seq
            let mut times: Vec<f64> = Vec::with_capacity(RUNS);
            for r in 1..=RUNS {
                let t0 = Instant::now();
                for &s in &start_nodes {
                    let _ = dfs(&graph, s);
                }
                let dt = t0.elapsed().as_secs_f64();
                times.push(dt);
                rows.push(format!("rust,weak,dfs,sequential,1,{},{:.9},0,0,{},{},{}", r, dt, nodes, degree, starts));
            }
            let avg = mean(&times);
            let sd = stddev_sample(&times);
            rows.push(format!("rust,weak,dfs,sequential,1,summary,0,{:.9},{:.9},{},{},{}", avg, sd, nodes, degree, starts));
        }

        //PAR for all cores
        //BFS par
        {
            let mut times: Vec<f64> = Vec::with_capacity(RUNS);
            for r in 1..=RUNS {
                let t0 = Instant::now();
                let _ = bfs_parallel(Arc::clone(&graph), 0, c);
                let dt = t0.elapsed().as_secs_f64();
                times.push(dt);
                rows.push(format!("rust,weak,bfs,parallel,{},{},{:.9},0,0,{},{},{}", c, r, dt, nodes, degree, starts));
            }
            let avg = mean(&times);
            let sd = stddev_sample(&times);
            rows.push(format!("rust,weak,bfs,parallel,{},summary,0,{:.9},{:.9},{},{},{}", c, avg, sd, nodes, degree, starts));
        }

        //DFS par
        {
            let mut times: Vec<f64> = Vec::with_capacity(RUNS);
            for r in 1..=RUNS {
                let t0 = Instant::now();
                let _ = dfs_parallel(Arc::clone(&graph), start_nodes.clone(), c);
                let dt = t0.elapsed().as_secs_f64();
                times.push(dt);
                rows.push(format!("rust,weak,dfs,parallel,{},{},{:.9},0,0,{},{},{}", c, r, dt, nodes, degree, starts));
            }
            let avg = mean(&times);
            let sd = stddev_sample(&times);
            rows.push(format!("rust,weak,dfs,parallel,{},summary,0,{:.9},{:.9},{},{},{}", c, avg, sd, nodes, degree, starts));
        }
    }

    append_csv_with_header(results_file, header, &rows);
    println!("Rust WEAK benchmark saved to {}", results_file);
}
