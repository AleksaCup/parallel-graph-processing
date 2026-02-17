use std::error::Error;
use std::fs;
use std::path::Path;

use plotters::prelude::*;

#[derive(Debug, Clone)]
struct BenchRow {
    algorithm: String,
    version: String,
    cores: usize,
    run: String,
    avg_time: f64,
}

fn parse_csv(path: &str) -> Result<Vec<BenchRow>, Box<dyn Error>> {
    let content = fs::read_to_string(path)?;
    let mut lines = content.lines();
    let header = lines
        .next()
        .ok_or("CSV file is empty, missing header")?;
    let columns: Vec<&str> = header.split(',').map(|s| s.trim()).collect();

    let idx_algorithm = columns
        .iter()
        .position(|c| *c == "algorithm")
        .ok_or("Missing 'algorithm' column")?;
    let idx_version = columns
        .iter()
        .position(|c| *c == "version")
        .ok_or("Missing 'version' column")?;
    let idx_cores = columns
        .iter()
        .position(|c| *c == "cores")
        .ok_or("Missing 'cores' column")?;
    let idx_run = columns
        .iter()
        .position(|c| *c == "run")
        .ok_or("Missing 'run' column")?;
    let idx_avg = columns
        .iter()
        .position(|c| *c == "avg_time")
        .ok_or("Missing 'avg_time' column")?;

    let mut rows = Vec::new();
    for line in lines {
        if line.trim().is_empty() {
            continue;
        }
        let parts: Vec<&str> = line.split(',').map(|s| s.trim()).collect();
        if parts.len() < columns.len() {
            continue;
        }
        let row = BenchRow {
            algorithm: parts[idx_algorithm].to_string(),
            version: parts[idx_version].to_string(),
            cores: parts[idx_cores].parse::<usize>()?,
            run: parts[idx_run].to_string(),
            avg_time: parts[idx_avg].parse::<f64>()?,
        };
        rows.push(row);
    }
    Ok(rows)
}

fn plot_scaling(
    title: &str,
    rows: &[BenchRow],
    output_path: &str,
) -> Result<(), Box<dyn Error>> {
    if rows.is_empty() {
        return Err("No rows to plot".into());
    }

    let mut series: Vec<(&str, &str, Vec<(usize, f64)>)> = Vec::new();
    for algorithm in ["bfs", "dfs"] {
        for version in ["sequential", "parallel"] {
            let points: Vec<(usize, f64)> = rows
                .iter()
                .filter(|r| r.algorithm == algorithm && r.version == version && r.run == "summary")
                .map(|r| (r.cores, r.avg_time))
                .collect();
            if !points.is_empty() {
                series.push((algorithm, version, points));
            }
        }
    }

    let max_core = series
        .iter()
        .flat_map(|(_, _, pts)| pts.iter().map(|(c, _)| *c))
        .max()
        .unwrap_or(1) as i32;
    let max_time = series
        .iter()
        .flat_map(|(_, _, pts)| pts.iter().map(|(_, t)| *t))
        .fold(0.0_f64, f64::max);

    let path = Path::new(output_path);
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent)?;
    }

    let root = BitMapBackend::new(output_path, (1200, 800)).into_drawing_area();
    root.fill(&WHITE)?;

    let mut chart = ChartBuilder::on(&root)
        .caption(title, ("sans-serif", 30))
        .margin(20)
        .x_label_area_size(40)
        .y_label_area_size(60)
        .build_cartesian_2d(1i32..(max_core + 1), 0f64..(max_time * 1.1))?;

    chart
        .configure_mesh()
        .x_desc("cores")
        .y_desc("avg time (s)")
        .draw()?;

    let colors = [
        &RED, &BLUE, &GREEN, &MAGENTA, &CYAN, &BLACK, &YELLOW, &RGBColor(255, 127, 80),
    ];

    for (idx, (algorithm, version, points)) in series.into_iter().enumerate() {
        let label = format!("{} {}", algorithm.to_uppercase(), version);
        let color = colors[idx % colors.len()];
        chart
            .draw_series(LineSeries::new(
                points.iter().map(|(c, t)| (*c as i32, *t)),
                color,
            ))?
            .label(label)
            .legend(move |(x, y)| {
                PathElement::new(vec![(x, y), (x + 20, y)], color)
            });
    }

    chart
        .configure_series_labels()
        .background_style(&WHITE.mix(0.8))
        .border_style(&BLACK)
        .draw()?;

    Ok(())
}

pub fn run_visualization() -> Result<(), Box<dyn Error>> {
    let strong_rows = parse_csv("data/results/rust_strong.csv")?;
    plot_scaling(
        "Rust strong scaling (avg time)",
        &strong_rows,
        "data/plots/rust_strong_scaling.png",
    )?;

    let weak_rows = parse_csv("data/results/rust_weak.csv")?;
    plot_scaling(
        "Rust weak scaling (avg time)",
        &weak_rows,
        "data/plots/rust_weak_scaling.png",
    )?;

    Ok(())
}