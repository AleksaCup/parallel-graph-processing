# INSTRUCTIONS

Ovaj fajl sadrzi uputstva za pokretanje projekta, benchmarka i generisanje izvestaja.

## 1. Python benchmarki

Pokretanje svih Python benchmarka:

```bash
python3 main.py
```

Pregled dostupnih suite-ova:

```bash
python3 main.py --list
```

Pokretanje samo odabranih suite-ova:

```bash
python3 main.py --only bfs_strong dfs_weak
```

Rezultati se upisuju u:

- `python/data/results/python_bfs_strong.csv`
- `python/data/results/python_dfs_strong.csv`
- `python/data/results/python_bfs_weak.csv`
- `python/data/results/python_dfs_weak.csv`

Napomena: svaki benchmark resetuje svoj CSV fajl pre upisa novih merenja.

Trenutno rucno odabrane velicine problema:

- Python strong BFS/DFS: `num_nodes=100_000`, `num_edges=300_000`
- Python strong DFS start cvorovi: `0..119`
- Python weak BFS: `BASE_NODES=25_000`, `BASE_EDGES=75_000`
- Python weak DFS: `BASE_NODES=25_000`, `BASE_EDGES=75_000`, `BASE_STARTS=40`

## 2. Rust benchmarkovi + vizualizacija

Pokretanje iz root foldera:
```bash
cargo run --manifest-path rust/Cargo.toml
```

Ovo pokrece:
- Rust strong scaling benchmark
- Rust weak scaling benchmark
- generisanje grafika za Python i Rust rezultate

Samo grafici (bez benchmarka):
```bash
cargo run --manifest-path rust/Cargo.toml -- --viz-only
```

Samo benchmarki (bez grafika):
```bash
cargo run --manifest-path rust/Cargo.toml -- --bench-only
```

Rust rezultati:
- `rust/data/results/rust_strong.csv`
- `rust/data/results/rust_weak.csv`

Grafici:
- `plots/python_strong_speedup.png`
- `plots/python_weak_speedup.png`
- `plots/rust_strong_speedup.png`
- `plots/rust_weak_speedup.png`

## 3. Generisanje izvestaja

Pokretanje:
```bash
python3 generate_report.py
```

## 4. Brza validacija

```bash
python3 test_seq.py
python3 test_par.py
cargo test --manifest-path rust/Cargo.toml
```
