mod benchmark;
mod components;
mod graph;
mod parallel;
mod sequential;
mod visualization;

use std::collections::HashSet;
use std::env;
use std::sync::Arc;

use benchmark::benchmark_strong::run as run_strong_benchmark;
use benchmark::benchmark_weak::run as run_weak_benchmark;
use components::{
    connected_components_bfs_parallel, connected_components_bfs_seq,
    connected_components_dfs_parallel, connected_components_dfs_seq,
};

use graph::Graph;
use parallel::bfs_par::bfs_parallel;
use parallel::dfs_par::dfs_parallel;
use sequential::bfs_seq::bfs;
use sequential::dfs_seq::dfs;
use visualization::run_visualization;

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let viz_only = args.iter().any(|a| a == "--viz-only");
    let bench_only = args.iter().any(|a| a == "--bench-only");
    let help = args.iter().any(|a| a == "-h" || a == "--help");

    if help {
        println!("Usage: cargo run --manifest-path rust/Cargo.toml -- [--viz-only|--bench-only]");
        println!("  --viz-only   generate plots only (requires existing CSV files)");
        println!("  --bench-only run benchmarks only (without plot generation)");
        return;
    }

    if viz_only && bench_only {
        eprintln!("Use either --viz-only or --bench-only, not both.");
        std::process::exit(2);
    }

    if viz_only {
        if let Err(err) = run_visualization() {
            eprintln!("Visualization failed: {}", err);
            std::process::exit(1);
        }
        return;
    }

    let mut g = Graph::new();

    g.add_edge(0, 1);
    g.add_edge(1, 2);
    g.add_edge(3, 4);
    g.add_edge(4, 5);

    let graph = Arc::new(g);

    //bfs
    let bfs_seq_res = bfs(&graph, 0);
    let bfs_par_res = bfs_parallel(Arc::clone(&graph), 0, 4);

    println!("BFS seq: {}", bfs_seq_res.len());
    println!("BFS par: {}", bfs_par_res.len());

    //dfs
    let start_nodes = vec![0, 3];

    let mut dfs_seq_res = HashSet::new();
    for s in &start_nodes {
        dfs_seq_res.extend(dfs(&graph, *s));
    }

    let dfs_par_res = dfs_parallel(Arc::clone(&graph), start_nodes, 4);

    println!("DFS seq: {}", dfs_seq_res.len());
    println!("DFS par: {}", dfs_par_res.len());

    let cc_bfs_seq = connected_components_bfs_seq(&graph);
    let cc_dfs_seq = connected_components_dfs_seq(&graph);
    let cc_bfs_par = connected_components_bfs_parallel(Arc::clone(&graph), 4);
    let cc_dfs_par = connected_components_dfs_parallel(Arc::clone(&graph), 4);

    println!("CC BFS seq: {}", cc_bfs_seq);
    println!("CC DFS seq: {}", cc_dfs_seq);
    println!("CC BFS par: {}", cc_bfs_par);
    println!("CC DFS par: {}", cc_dfs_par);

    run_strong_benchmark();
    run_weak_benchmark();

    if bench_only {
        return;
    }

    if let Err(err) = run_visualization() {
        eprintln!("Visualization failed: {}", err);
    }
}
