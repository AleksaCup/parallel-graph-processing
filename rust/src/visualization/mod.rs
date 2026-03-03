use std::collections::{BTreeSet, HashMap};
use std::error::Error;
use std::fs;
use std::path::{Path, PathBuf};

use plotters::prelude::*;

#[derive(Debug, Clone)]
struct BenchRow {
    algorithm: String,
    version: String,
    cores: usize,
    run: Option<String>,
    time: f64,
}

#[derive(Debug, Clone)]
struct PlotSeries {
    label: String,
    points: Vec<(usize, f64)>,
    color: RGBColor,
}

fn parse_csv_rows(path: &Path) -> Result<Vec<HashMap<String, String>>, Box<dyn Error>> {
    let content = fs::read_to_string(path)?;
    let mut lines = content.lines();
    let header = lines.next().ok_or("CSV file is empty, missing header")?;
    let columns: Vec<&str> = header.split(',').map(|s| s.trim()).collect();

    let mut rows = Vec::new();
    for line in lines {
        if line.trim().is_empty() {
            continue;
        }

        let values: Vec<&str> = line.split(',').map(|s| s.trim()).collect();
        if values.len() < columns.len() {
            continue;
        }

        let mut row = HashMap::new();
        for (idx, column) in columns.iter().enumerate() {
            row.insert((*column).to_string(), values[idx].to_string());
        }
        rows.push(row);
    }

    Ok(rows)
}

fn parse_rust_bench(path: &Path) -> Result<Vec<BenchRow>, Box<dyn Error>> {
    let rows = parse_csv_rows(path)?;
    let mut parsed = Vec::new();

    for row in rows {
        let run = row.get("run").cloned();
        if run.as_deref() != Some("summary") {
            continue;
        }

        let algorithm = row.get("algorithm").ok_or("Missing algorithm")?.to_string();
        let version = row.get("version").ok_or("Missing version")?.to_string();
        let cores = row.get("cores").ok_or("Missing cores")?.parse::<usize>()?;
        let time = row
            .get("avg_time")
            .ok_or("Missing avg_time")?
            .parse::<f64>()?;

        parsed.push(BenchRow {
            algorithm,
            version,
            cores,
            run,
            time,
        });
    }

    Ok(parsed)
}

fn parse_python_bench(path: &Path, algorithm: &str) -> Result<Vec<BenchRow>, Box<dyn Error>> {
    let rows = parse_csv_rows(path)?;
    let mut parsed = Vec::new();

    for row in rows {
        let run = row.get("run").cloned();
        if run.as_deref() != Some("summary") {
            continue;
        }

        let version = row.get("version").ok_or("Missing version")?.to_string();
        let cores = row.get("cores").ok_or("Missing cores")?.parse::<usize>()?;
        let time = row
            .get("avg_time")
            .ok_or("Missing avg_time")?
            .parse::<f64>()?;

        parsed.push(BenchRow {
            algorithm: algorithm.to_string(),
            version,
            cores,
            run,
            time,
        });
    }

    Ok(parsed)
}

fn collect_rust_rows(root: &Path, scaling: &str) -> Result<Vec<BenchRow>, Box<dyn Error>> {
    match scaling {
        "strong" => parse_rust_bench(&root.join("rust/data/results/rust_strong.csv")),
        "weak" => parse_rust_bench(&root.join("rust/data/results/rust_weak.csv")),
        _ => Err("Unsupported scaling type".into()),
    }
}

fn collect_python_rows(root: &Path, scaling: &str) -> Result<Vec<BenchRow>, Box<dyn Error>> {
    let (bfs_path, dfs_path) = match scaling {
        "strong" => (
            root.join("python/data/results/python_bfs_strong.csv"),
            root.join("python/data/results/python_dfs_strong.csv"),
        ),
        "weak" => (
            root.join("python/data/results/python_bfs_weak.csv"),
            root.join("python/data/results/python_dfs_weak.csv"),
        ),
        _ => return Err("Unsupported scaling type".into()),
    };

    if !bfs_path.exists() || !dfs_path.exists() {
        return Ok(Vec::new());
    }

    let mut rows = parse_python_bench(&bfs_path, "bfs")?;
    rows.extend(parse_python_bench(&dfs_path, "dfs")?);
    Ok(rows)
}

fn time_for(rows: &[BenchRow], algorithm: &str, version: &str, cores: usize) -> Option<f64> {
    rows.iter()
        .find(|r| {
            r.algorithm == algorithm
                && r.version == version
                && r.cores == cores
                && r.run.as_deref() == Some("summary")
        })
        .map(|r| r.time)
}

fn unique_cores(rows: &[BenchRow]) -> Vec<usize> {
    let mut set = BTreeSet::new();
    for row in rows {
        if row.run.as_deref() == Some("summary") {
            set.insert(row.cores);
        }
    }
    set.into_iter().collect()
}

fn estimate_f_from_measured(points: &[(usize, f64)], scaling: &str) -> Option<f64> {
    // koristi prvo p > 1 za procenu sekvencijalnog dela
    let (p, s) = points.iter().find(|(p, s)| *p > 1 && *s > 0.0)?;
    let p = *p as f64;
    let s = *s;

    let f = if scaling == "strong" {
        // iz Amdahl relacije: f = (1/S - 1/p) / (1 - 1/p)
        (1.0 / s - 1.0 / p) / (1.0 - 1.0 / p)
    } else {
        // iz Gustafson relacije: S = p - f*(p-1) => f = (p-S)/(p-1)
        (p - s) / (p - 1.0)
    };
    Some(f.clamp(0.0, 1.0))
}

fn amdahl_speedup(p: usize, f: f64) -> f64 {
    let p = p as f64;
    1.0 / (f + (1.0 - f) / p)
}

fn gustafson_speedup(p: usize, f: f64) -> f64 {
    let p = p as f64;
    p - f * (p - 1.0)
}

fn build_speedup_series(rows: &[BenchRow], scaling: &str) -> Vec<PlotSeries> {
    let cores = unique_cores(rows);
    let mut series = Vec::new();

    for (algorithm, color) in [("bfs", RED), ("dfs", BLUE)] {
        let baseline = if scaling == "strong" {
            time_for(rows, algorithm, "sequential", 1)
        } else {
            time_for(rows, algorithm, "parallel", 1)
                .or_else(|| time_for(rows, algorithm, "sequential", 1))
        };

        if let Some(t1) = baseline {
            let mut pts = Vec::new();
            for &core in &cores {
                if let Some(tp) = time_for(rows, algorithm, "parallel", core).or_else(|| {
                    if core == 1 {
                        time_for(rows, algorithm, "sequential", 1)
                    } else {
                        None
                    }
                }) {
                    let measured = if scaling == "strong" {
                        t1 / tp
                    } else {
                        (core as f64) * (t1 / tp)
                    };
                    pts.push((core, measured));
                }
            }

            if !pts.is_empty() {
                series.push(PlotSeries {
                    label: format!("{} measured", algorithm.to_uppercase()),
                    points: pts,
                    color,
                });
            }
        }
    }

    // fallback ako procena ne uspe
    let mut f_est = 0.1_f64;

    // proceni f iz prve merene serije
    if let Some(first_measured) = series.first() {
        if let Some(f) = estimate_f_from_measured(&first_measured.points, scaling) {
            f_est = f;
        }
    }

    // teorijska linija(Amdahl ili Gustafson) na osnovu procenjenog f
    let theory_points: Vec<(usize, f64)> = cores
        .iter()
        .map(|&c| {
            let y = if scaling == "strong" {
                amdahl_speedup(c, f_est)
            } else {
                gustafson_speedup(c, f_est)
            };
            (c, y)
        })
        .collect();

    series.push(PlotSeries {
        label: if scaling == "strong" {
            format!("Amdahl theoretical (f={:.3})", f_est)
        } else {
            format!("Gustafson theoretical (f={:.3})", f_est)
        },
        points: theory_points,
        color: GREEN,
    });

    //idealna S=p linija samo zbog poredjenja
    let ideal_points: Vec<(usize, f64)> = cores.iter().map(|&c| (c, c as f64)).collect();
    series.push(PlotSeries {
        label: "Ideal linear (S=p)".to_string(),
        points: ideal_points,
        color: MAGENTA,
    });

    series
}

fn plot_speedup(
    title: &str,
    rows: &[BenchRow],
    scaling: &str,
    output_path: &Path,
) -> Result<(), Box<dyn Error>> {
    let series = build_speedup_series(rows, scaling);
    if series.is_empty() {
        return Err("No series available for speedup plotting".into());
    }

    let max_core = series
        .iter()
        .flat_map(|s| s.points.iter().map(|(c, _)| *c))
        .max()
        .unwrap_or(1) as i32;
    let max_speedup = series
        .iter()
        .flat_map(|s| s.points.iter().map(|(_, y)| *y))
        .fold(0.0_f64, f64::max)
        .max(1.0);

    if let Some(parent) = output_path.parent() {
        fs::create_dir_all(parent)?;
    }

    let root = BitMapBackend::new(output_path, (1200, 800)).into_drawing_area();
    root.fill(&WHITE)?;

    let mut chart = ChartBuilder::on(&root)
        .caption(title, ("sans-serif", 30))
        .margin(20)
        .x_label_area_size(40)
        .y_label_area_size(60)
        .build_cartesian_2d(1i32..(max_core + 1), 0f64..(max_speedup * 1.15))?;

    chart
        .configure_mesh()
        .x_desc("cores")
        .y_desc("speedup")
        .draw()?;

    for s in series {
        chart
            .draw_series(LineSeries::new(
                s.points.iter().map(|(x, y)| (*x as i32, *y)),
                &s.color,
            ))?
            .label(s.label)
            .legend(move |(x, y)| PathElement::new(vec![(x, y), (x + 20, y)], s.color));
    }

    chart
        .configure_series_labels()
        .background_style(WHITE.mix(0.8))
        .border_style(BLACK)
        .draw()?;

    Ok(())
}

fn repo_root() -> Result<PathBuf, Box<dyn Error>> {
    let crate_dir = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    crate_dir
        .parent()
        .map(Path::to_path_buf)
        .ok_or_else(|| "Failed to detect repository root".into())
}

pub fn run_visualization() -> Result<(), Box<dyn Error>> {
    let root = repo_root()?;
    let plots_dir = root.join("plots");

    for language in ["rust", "python"] {
        for scaling in ["strong", "weak"] {
            let rows = if language == "rust" {
                collect_rust_rows(&root, scaling)?
            } else {
                collect_python_rows(&root, scaling)?
            };

            if rows.is_empty() {
                println!(
                    "Skipping {} {} plot: missing benchmark CSV files",
                    language, scaling
                );
                continue;
            }

            let output = plots_dir.join(format!("{}_{}_speedup.png", language, scaling));
            let title = format!("{} {} scaling (speedup)", language.to_uppercase(), scaling);

            plot_speedup(&title, &rows, scaling, &output)?;
            println!("Saved plot: {}", output.display());
        }
    }

    Ok(())
}
