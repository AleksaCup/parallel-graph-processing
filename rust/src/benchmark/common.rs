use std::cmp::Ordering;
use std::fs::{File, create_dir_all};
use std::io::Write;
use std::path::Path;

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

fn percentile(sorted: &[f64], p: f64) -> f64 {
    if sorted.len() == 1 {
        return sorted[0];
    }

    let rank = p * (sorted.len() - 1) as f64;
    let lo = rank.floor() as usize;
    let hi = rank.ceil() as usize;
    if lo == hi {
        sorted[lo]
    } else {
        sorted[lo] + (sorted[hi] - sorted[lo]) * (rank - lo as f64)
    }
}

pub fn outlier_flags_iqr(xs: &[f64]) -> Vec<bool> {
    if xs.len() < 4 {
        return vec![false; xs.len()];
    }

    let mut sorted = xs.to_vec();
    sorted.sort_by(|a, b| a.partial_cmp(b).unwrap_or(Ordering::Equal));

    let q1 = percentile(&sorted, 0.25);
    let q3 = percentile(&sorted, 0.75);
    let iqr = q3 - q1;
    let low = q1 - 1.5 * iqr;
    let high = q3 + 1.5 * iqr;

    xs.iter().map(|x| *x < low || *x > high).collect()
}

pub fn write_csv_with_header(path: &Path, header: &str, rows: &[String]) {
    if let Some(parent) = path.parent() {
        let _ = create_dir_all(parent);
    }

    let mut file = File::create(path).expect("Failed to open results CSV");
    writeln!(file, "{}", header).expect("Failed to write CSV header");

    for r in rows {
        writeln!(file, "{}", r).expect("Failed to write CSV row");
    }
}
