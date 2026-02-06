use std::fs::{create_dir_all, OpenOptions};
use std::io::Write;

pub const RUNS: usize = 30;
pub const CORES: [usize; 4] = [1, 2, 4, 8];

pub fn mean(xs: &[f64]) -> f64 {
    xs.iter().sum::<f64>() / xs.len() as f64
}

pub fn stddev_sample(xs: &[f64]) -> f64 {
    if xs.len() < 2 {
        return 0.0;
    }
    let m = mean(xs);
    let var = xs.iter().map(|x| (x - m) * (x - m)).sum::<f64>() / (xs.len() as f64 - 1.0);
    var.sqrt()
}

pub fn ensure_results_dir() {
    let _ = create_dir_all("data/results");
}

pub fn append_csv_with_header(path: &str, header: &str, rows: &[String]) {
    ensure_results_dir();

    let mut file = OpenOptions::new()
        .create(true)
        .append(true)
        .open(path)
        .expect("Failed to open results CSV");

    let file_is_empty = file.metadata().map(|m| m.len() == 0).unwrap_or(true);
    if file_is_empty {
        writeln!(file, "{}", header).expect("Failed to write CSV header");
    }

    for r in rows {
        writeln!(file, "{}", r).expect("Failed to write CSV row");
    }
}
