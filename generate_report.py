from __future__ import annotations

import csv
import datetime as dt
import html
import os
import platform
import re
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


ROOT = Path(__file__).resolve().parent
REPORT_PATH = ROOT / "REPORT.md"
REPORT_DOCX_PATH = ROOT / "REPORT.docx"

PYTHON_RESULTS = {
    ("python", "strong"): [
        ROOT / "python/data/results/python_bfs_strong.csv",
        ROOT / "python/data/results/python_dfs_strong.csv",
    ],
    ("python", "weak"): [
        ROOT / "python/data/results/python_bfs_weak.csv",
        ROOT / "python/data/results/python_dfs_weak.csv",
    ],
}

RUST_RESULTS = {
    ("rust", "strong"): ROOT / "rust/data/results/rust_strong.csv",
    ("rust", "weak"): ROOT / "rust/data/results/rust_weak.csv",
}


@dataclass(frozen=True)
class Summary:
    language: str
    scaling: str
    algorithm: str
    version: str
    cores: int
    avg_time: float
    std_dev: float
    outlier_count: int


def run_cmd(args: List[str]) -> str:
    try:
        completed = subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return "N/A"

    if completed.returncode != 0:
        return "N/A"

    output = completed.stdout.strip()
    return output if output else "N/A"


def sysctl_value(key: str) -> str:
    out = run_cmd(["sysctl", "-n", key])
    return out if out != "N/A" else "N/A"


def parse_system_profiler_hardware() -> Dict[str, str]:
    raw = run_cmd(["system_profiler", "SPHardwareDataType"])
    if raw == "N/A":
        return {}

    data: Dict[str, str] = {}
    for line in raw.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip().lower()] = value.strip()
    return data


def parse_plotters_version() -> str:
    cargo_toml = ROOT / "rust/Cargo.toml"
    if not cargo_toml.exists():
        return "N/A"

    content = cargo_toml.read_text(encoding="utf-8")
    m = re.search(r'plotters\s*=\s*"([^"]+)"', content)
    return m.group(1) if m else "N/A"


def parse_summary_rows(path: Path, default_language: str, default_scaling: str) -> List[Summary]:
    if not path.exists():
        return []

    rows: List[Summary] = []
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("run") != "summary":
                continue

            language = row.get("language") or default_language
            scaling = row.get("scaling") or default_scaling
            algorithm = row.get("algorithm", "").strip()
            version = row.get("version", "").strip()
            cores = int(row.get("cores", "0"))
            avg_time = float(row.get("avg_time", "0") or 0)
            std_dev = float(row.get("std_dev", "0") or 0)
            outlier_count = int(row.get("outlier_count", "0") or 0)

            rows.append(
                Summary(
                    language=language,
                    scaling=scaling,
                    algorithm=algorithm,
                    version=version,
                    cores=cores,
                    avg_time=avg_time,
                    std_dev=std_dev,
                    outlier_count=outlier_count,
                )
            )
    return rows


def collect_summaries() -> List[Summary]:
    summaries: List[Summary] = []

    for key, files in PYTHON_RESULTS.items():
        language, scaling = key
        for p in files:
            summaries.extend(parse_summary_rows(p, language, scaling))

    for key, file_path in RUST_RESULTS.items():
        language, scaling = key
        summaries.extend(parse_summary_rows(file_path, language, scaling))

    return summaries


def index_summaries(summaries: Iterable[Summary]) -> Dict[Tuple[str, str, str, str, int], Summary]:
    return {
        (s.language, s.scaling, s.algorithm, s.version, s.cores): s
        for s in summaries
    }


def get_summary(
    idx: Dict[Tuple[str, str, str, str, int], Summary],
    language: str,
    scaling: str,
    algorithm: str,
    version: str,
    cores: int,
) -> Optional[Summary]:
    return idx.get((language, scaling, algorithm, version, cores))


def speedups_for(
    idx: Dict[Tuple[str, str, str, str, int], Summary],
    language: str,
    scaling: str,
    algorithm: str,
) -> List[Tuple[int, float]]:
    seq1 = get_summary(idx, language, scaling, algorithm, "sequential", 1)
    par1 = get_summary(idx, language, scaling, algorithm, "parallel", 1)

    if scaling == "strong":
        baseline = seq1.avg_time if seq1 else None
    else:
        baseline = par1.avg_time if par1 else (seq1.avg_time if seq1 else None)

    if baseline is None or baseline <= 0:
        return []

    cores = sorted(
        {
            s.cores
            for s in idx.values()
            if s.language == language and s.scaling == scaling and s.algorithm == algorithm
        }
    )

    points: List[Tuple[int, float]] = []
    for c in cores:
        par = get_summary(idx, language, scaling, algorithm, "parallel", c)
        if par is not None:
            tp = par.avg_time
        elif c == 1 and seq1 is not None:
            tp = seq1.avg_time
        else:
            continue

        if tp > 0:
            if scaling == "strong":
                speedup = baseline / tp
            else:
                # Gustafson weak scaling uses scaled speedup S(p) = p * T1 / Tp
                speedup = float(c) * (baseline / tp)
            points.append((c, speedup))

    return points


def estimate_f(points: List[Tuple[int, float]], scaling: str) -> Optional[float]:
    values = []
    for p, s in points:
        if p <= 1 or s <= 0:
            continue
        pf = float(p)
        if scaling == "strong":
            # Amdahl inverse: S = 1 / (f + (1-f)/p)
            f = (1.0 / s - 1.0 / pf) / (1.0 - 1.0 / pf)
        else:
            # Gustafson inverse: S = p - f*(p-1)
            f = (pf - s) / (pf - 1.0)
        values.append(max(0.0, min(1.0, f)))

    if not values:
        return None
    return sum(values) / len(values)


def amdahl_speedup(p: int, f: float) -> float:
    return 1.0 / (f + (1.0 - f) / float(p))


def gustafson_speedup(p: int, f: float) -> float:
    pf = float(p)
    return pf - f * (pf - 1.0)


def format_float(x: Optional[float], digits: int = 6) -> str:
    if x is None:
        return "N/A"
    return f"{x:.{digits}f}"


def bytes_to_gib_str(raw: str) -> str:
    try:
        b = int(raw)
        gib = b / (1024**3)
        return f"{gib:.2f} GiB"
    except (ValueError, TypeError):
        return raw


def support_rows(
    idx: Dict[Tuple[str, str, str, str, int], Summary],
    language: str,
    scaling: str,
) -> List[Tuple[str, int, float, float, int, float]]:
    rows: List[Tuple[str, int, float, float, int, float]] = []

    for algorithm in ["bfs", "dfs"]:
        sp = dict(speedups_for(idx, language, scaling, algorithm))
        available_cores = sorted(
            {
                s.cores
                for s in idx.values()
                if s.language == language and s.scaling == scaling and s.algorithm == algorithm
            }
        )
        for c in available_cores:
            summary = get_summary(idx, language, scaling, algorithm, "parallel", c)
            if summary is None and c == 1:
                summary = get_summary(idx, language, scaling, algorithm, "sequential", 1)
            if summary is None:
                continue

            rows.append(
                (
                    algorithm.upper(),
                    c,
                    summary.avg_time,
                    summary.std_dev,
                    summary.outlier_count,
                    sp.get(c, 0.0),
                )
            )

    return rows


def support_table_md(
    idx: Dict[Tuple[str, str, str, str, int], Summary],
    language: str,
    scaling: str,
) -> str:
    lines = [
        "| Algorithm | Cores | Avg time (s) | Std dev (s) | Outliers | Measured speedup |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for alg, cores, avg_t, sd, outliers, speedup in support_rows(idx, language, scaling):
        lines.append(
            "| {} | {} | {:.6f} | {:.6f} | {} | {:.6f} |".format(
                alg, cores, avg_t, sd, outliers, speedup
            )
        )
    return "\n".join(lines)


def max_speedup(
    idx: Dict[Tuple[str, str, str, str, int], Summary],
    language: str,
    scaling: str,
    algorithm: str,
) -> float:
    pts = speedups_for(idx, language, scaling, algorithm)
    if not pts:
        return 0.0
    return max(s for _, s in pts)


def strong_analysis_rows(
    idx: Dict[Tuple[str, str, str, str, int], Summary],
    language: str,
) -> List[Tuple[str, float, float, float, float]]:
    rows: List[Tuple[str, float, float, float, float]] = []
    for algorithm in ["bfs", "dfs"]:
        f = estimate_f(speedups_for(idx, language, "strong", algorithm), "strong")
        if f is None:
            rows.append((algorithm.upper(), 0.0, 0.0, 0.0, 0.0))
            continue

        s_inf = (1.0 / f) if f > 0 else float("inf")
        rows.append(
            (
                algorithm.upper(),
                f * 100.0,
                (1.0 - f) * 100.0,
                amdahl_speedup(8, f),
                s_inf,
            )
        )
    return rows


def theorem_table_md(
    idx: Dict[Tuple[str, str, str, str, int], Summary],
) -> str:
    lines = [
        "| Language | Algorithm | f_seq strong (%) | f_seq weak (%) | Amdahl S(8) | Gustafson S(8) |",
        "|---|---|---:|---:|---:|---:|",
    ]

    for language in ["python", "rust"]:
        for algorithm in ["bfs", "dfs"]:
            strong_points = speedups_for(idx, language, "strong", algorithm)
            weak_points = speedups_for(idx, language, "weak", algorithm)
            f_strong = estimate_f(strong_points, "strong")
            f_weak = estimate_f(weak_points, "weak")
            if f_strong is None or f_weak is None:
                lines.append(
                    f"| {language.upper()} | {algorithm.upper()} | N/A | N/A | N/A | N/A |"
                )
                continue

            lines.append(
                "| {} | {} | {:.2f} | {:.2f} | {:.4f} | {:.4f} |".format(
                    language.upper(),
                    algorithm.upper(),
                    f_strong * 100.0,
                    f_weak * 100.0,
                    amdahl_speedup(8, f_strong),
                    gustafson_speedup(8, f_weak),
                )
            )
    return "\n".join(lines)


def html_table(headers: List[str], rows: List[List[str]]) -> str:
    head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    body_rows = []
    for row in rows:
        cols = "".join(f"<td>{html.escape(c)}</td>" for c in row)
        body_rows.append(f"<tr>{cols}</tr>")
    body = "".join(body_rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def support_table_html(
    idx: Dict[Tuple[str, str, str, str, int], Summary],
    language: str,
    scaling: str,
) -> str:
    rows = [
        [
            alg,
            str(cores),
            f"{avg_t:.6f}",
            f"{sd:.6f}",
            str(outliers),
            f"{speedup:.6f}",
        ]
        for alg, cores, avg_t, sd, outliers, speedup in support_rows(idx, language, scaling)
    ]
    return html_table(
        ["Algorithm", "Cores", "Avg time (s)", "Std dev (s)", "Outliers", "Measured speedup"],
        rows,
    )


def theorem_table_html(
    idx: Dict[Tuple[str, str, str, str, int], Summary],
) -> str:
    rows: List[List[str]] = []
    for language in ["python", "rust"]:
        for algorithm in ["bfs", "dfs"]:
            strong_points = speedups_for(idx, language, "strong", algorithm)
            weak_points = speedups_for(idx, language, "weak", algorithm)
            f_strong = estimate_f(strong_points, "strong")
            f_weak = estimate_f(weak_points, "weak")
            if f_strong is None or f_weak is None:
                rows.append([language.upper(), algorithm.upper(), "N/A", "N/A", "N/A", "N/A"])
                continue

            rows.append(
                [
                    language.upper(),
                    algorithm.upper(),
                    f"{f_strong * 100.0:.2f}",
                    f"{f_weak * 100.0:.2f}",
                    f"{amdahl_speedup(8, f_strong):.4f}",
                    f"{gustafson_speedup(8, f_weak):.4f}",
                ]
            )

    return html_table(
        [
            "Language",
            "Algorithm",
            "f_seq strong (%)",
            "f_seq weak (%)",
            "Amdahl S(8)",
            "Gustafson S(8)",
        ],
        rows,
    )


def comparison_table_html(
    idx: Dict[Tuple[str, str, str, str, int], Summary],
) -> str:
    rows: List[List[str]] = []
    for algorithm in ["bfs", "dfs"]:
        rows.append(
            [
                algorithm.upper(),
                f"{max_speedup(idx, 'python', 'strong', algorithm):.4f}",
                f"{max_speedup(idx, 'rust', 'strong', algorithm):.4f}",
                f"{max_speedup(idx, 'python', 'weak', algorithm):.4f}",
                f"{max_speedup(idx, 'rust', 'weak', algorithm):.4f}",
            ]
        )

    return html_table(
        ["Algorithm", "Python strong max", "Rust strong max", "Python weak max", "Rust weak max"],
        rows,
    )


def build_docx_html(summaries: List[Summary]) -> str:
    idx = index_summaries(summaries)
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sw_vers = run_cmd(["sw_vers"])
    hw = parse_system_profiler_hardware()
    cpu_model = hw.get("chip", sysctl_value("machdep.cpu.brand_string"))
    core_line = hw.get("total number of cores", "N/A")
    physical = core_line.split("(")[0].strip() if core_line != "N/A" else sysctl_value("hw.physicalcpu")
    logical = sysctl_value("hw.logicalcpu")
    if logical == "N/A" and physical != "N/A":
        logical = physical
    mem = bytes_to_gib_str(sysctl_value("hw.memsize"))
    if mem == "N/A":
        mem = hw.get("memory", "N/A")

    plot_py_strong = (ROOT / "plots/python_strong_speedup.png").as_uri()
    plot_rust_strong = (ROOT / "plots/rust_strong_speedup.png").as_uri()
    plot_py_weak = (ROOT / "plots/python_weak_speedup.png").as_uri()
    plot_rust_weak = (ROOT / "plots/rust_weak_speedup.png").as_uri()

    py_analysis = strong_analysis_rows(idx, "python")
    rust_analysis = strong_analysis_rows(idx, "rust")

    def analysis_table(rows: List[Tuple[str, float, float, float, float]]) -> str:
        prepared = []
        for alg, f_seq, f_par, s8, s_inf in rows:
            s_inf_str = f"{s_inf:.4f}" if s_inf != float("inf") else "inf"
            prepared.append([alg, f"{f_seq:.2f}", f"{f_par:.2f}", f"{s8:.4f}", s_inf_str])
        return html_table(
            ["Algorithm", "f_seq (%)", "f_par (%)", "Amdahl S(8)", "Amdahl S(inf)"],
            prepared,
        )

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <style>
    body {{ font-family: Arial, sans-serif; line-height: 1.45; }}
    h1, h2, h3 {{ margin-top: 20px; }}
    table {{ border-collapse: collapse; width: 100%; margin: 10px 0 16px 0; }}
    th, td {{ border: 1px solid #666; padding: 6px; text-align: left; }}
    th {{ background: #ececec; }}
    img {{ max-width: 100%; margin: 8px 0 14px 0; }}
    .meta {{ margin-bottom: 14px; }}
  </style>
</head>
<body>
  <h1>Izvestaj o eksperimentima jakog i slabog skaliranja</h1>
  <p class="meta"><b>Tema:</b> Parallel Graph Processing (BFS/DFS, Python i Rust)<br/>
  <b>Predmet:</b> Napredne tehnike programiranja<br/>
  <b>Generisano:</b> {html.escape(now)}</p>

  <h2>1. Eksperimentalno okruzenje</h2>
  <h3>1.1 Tehnicki detalji softverske i hardverske arhitekture</h3>
  <ul>
    <li>Model procesora: {html.escape(cpu_model)}</li>
    <li>Broj fizickih/logickih jezgara: {html.escape(physical)}/{html.escape(logical)}</li>
    <li>Radni takt: {html.escape(sysctl_value("hw.cpufrequency"))}</li>
    <li>Cache organizacija: L1i={html.escape(sysctl_value("hw.l1icachesize"))}, L1d={html.escape(sysctl_value("hw.l1dcachesize"))}, L2={html.escape(sysctl_value("hw.l2cachesize"))}, L3={html.escape(sysctl_value("hw.l3cachesize"))}</li>
    <li>Broj NUMA node-ova: 1 (single-socket / UMA)</li>
    <li>RAM: {html.escape(mem)}</li>
    <li>Operativni sistem: {html.escape(platform.platform())}</li>
    <li>Python: {html.escape(sys.version.split()[0])}</li>
    <li>Rust: {html.escape(run_cmd(["rustc", "--version"]))}</li>
    <li>Cargo: {html.escape(run_cmd(["cargo", "--version"]))}</li>
    <li>Plotters: {html.escape(parse_plotters_version())}</li>
  </ul>
  <p><b>Dodatni OS detalji:</b><br/><pre>{html.escape(sw_vers)}</pre></p>

  <h2>2. Metodologija merenja</h2>
  <p>Za svaku kombinaciju parametara (broj jezgara, velicina problema, tip skaliranja), program je pokretan 30 puta. Racunati su srednje vreme, standardna devijacija i broj outlier-a (IQR metoda: Q1-1.5*IQR, Q3+1.5*IQR).</p>
  <p>Strong scaling koristi ubrzanje S_strong = T(1) / T(p), dok weak scaling koristi Gustafson-ovo skalirano ubrzanje S_weak = p * T(1) / T(p).</p>
  <p>Strong scaling koristi fiksnu velicinu problema, dok weak scaling proporcionalno povecava posao sa brojem jezgara (nodes/edges/starts).</p>

  <h2>3. Jako skaliranje (Strong Scaling)</h2>
  <h3>3.1 Opis eksperimenta</h3>
  <p>Menja se samo broj jezgara (1,2,4,8), velicina problema ostaje fiksna.</p>

  <h3>3.2 Rezultati - Python</h3>
  {support_table_html(idx, "python", "strong")}
  <img src="{plot_py_strong}" alt="Python strong scaling plot"/>

  <h3>3.3 Amdahl analiza - Python</h3>
  {analysis_table(py_analysis)}

  <h3>3.4 Rezultati - Rust</h3>
  {support_table_html(idx, "rust", "strong")}
  <img src="{plot_rust_strong}" alt="Rust strong scaling plot"/>

  <h3>3.5 Amdahl analiza - Rust</h3>
  {analysis_table(rust_analysis)}

  <h2>4. Slabo skaliranje (Weak Scaling)</h2>
  <h3>4.1 Opis eksperimenta</h3>
  <p>Posao raste proporcionalno broju jezgara, da bi posao po jezgru ostao priblizno konstantan.</p>

  <h3>4.2 Rezultati - Python</h3>
  {support_table_html(idx, "python", "weak")}
  <img src="{plot_py_weak}" alt="Python weak scaling plot"/>

  <h3>4.3 Rezultati - Rust</h3>
  {support_table_html(idx, "rust", "weak")}
  <img src="{plot_rust_weak}" alt="Rust weak scaling plot"/>

  <h3>4.4 Gustafson analiza</h3>
  {theorem_table_html(idx)}

  <h2>5. Poredjenje Python i Rust implementacije</h2>
  {comparison_table_html(idx)}

  <h2>6. Uticaj hardverske arhitekture</h2>
  <p>Na vecem broju jezgara performanse su ogranicene i overhead-om (proces/thread koordinacija), i memorijskim podsistemom (propusni opseg i deljeni cache). Kod memory-bound obrazaca linearno skaliranje je tesko odrzati.</p>

  <h2>7. Zakljucak</h2>
  <p>Izvestaj prikazuje strong/weak eksperimente za Python i Rust implementacije. U dokument su ukljucene potporne tabele (avg/std/outlier), teorijske granice po Amdahl/Gustafson modelima i grafici za sva 4 obavezna slucaja.</p>
</body>
</html>
"""


def write_docx_report(summaries: List[Summary]) -> bool:
    idx = index_summaries(summaries)

    def esc(text: str) -> str:
        return html.escape(text, quote=False)

    def p(text: str, bold: bool = False) -> str:
        if bold:
            return (
                "<w:p><w:r><w:rPr><w:b/></w:rPr>"
                f"<w:t xml:space=\"preserve\">{esc(text)}</w:t>"
                "</w:r></w:p>"
            )
        return (
            "<w:p><w:r>"
            f"<w:t xml:space=\"preserve\">{esc(text)}</w:t>"
            "</w:r></w:p>"
        )

    def table(headers: List[str], rows: List[List[str]]) -> str:
        header_cells = "".join(
            f"<w:tc><w:p><w:r><w:rPr><w:b/></w:rPr><w:t>{esc(h)}</w:t></w:r></w:p></w:tc>"
            for h in headers
        )
        header_row = f"<w:tr>{header_cells}</w:tr>"

        data_rows = []
        for row in rows:
            cells = "".join(
                f"<w:tc><w:p><w:r><w:t>{esc(col)}</w:t></w:r></w:p></w:tc>"
                for col in row
            )
            data_rows.append(f"<w:tr>{cells}</w:tr>")

        return (
            "<w:tbl>"
            "<w:tblPr><w:tblW w:w=\"0\" w:type=\"auto\"/>"
            "<w:tblBorders>"
            "<w:top w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"auto\"/>"
            "<w:left w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"auto\"/>"
            "<w:bottom w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"auto\"/>"
            "<w:right w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"auto\"/>"
            "<w:insideH w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"auto\"/>"
            "<w:insideV w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"auto\"/>"
            "</w:tblBorders></w:tblPr>"
            f"{header_row}{''.join(data_rows)}"
            "</w:tbl>"
        )

    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    hw = parse_system_profiler_hardware()
    cpu_model = hw.get("chip", sysctl_value("machdep.cpu.brand_string"))
    core_line = hw.get("total number of cores", "N/A")
    physical = core_line.split("(")[0].strip() if core_line != "N/A" else sysctl_value("hw.physicalcpu")
    logical = sysctl_value("hw.logicalcpu")
    if logical == "N/A" and physical != "N/A":
        logical = physical
    mem = bytes_to_gib_str(sysctl_value("hw.memsize"))
    if mem == "N/A":
        mem = hw.get("memory", "N/A")

    blocks: List[str] = []
    blocks.append(p("Izvestaj o eksperimentima jakog i slabog skaliranja", bold=True))
    blocks.append(p("Tema: Parallel Graph Processing (BFS/DFS, Python i Rust)"))
    blocks.append(p(f"Generisano: {now}"))

    blocks.append(p("1. Eksperimentalno okruzenje", bold=True))
    blocks.append(p("1.1 Tehnicki detalji softverske i hardverske arhitekture sistema", bold=True))
    blocks.append(p(f"Model procesora: {cpu_model}"))
    blocks.append(p(f"Fizicka/logicka jezgra: {physical}/{logical}"))
    blocks.append(p(f"Radni takt: {sysctl_value('hw.cpufrequency')}"))
    blocks.append(
        p(
            "Cache organizacija: "
            f"L1i={sysctl_value('hw.l1icachesize')}, "
            f"L1d={sysctl_value('hw.l1dcachesize')}, "
            f"L2={sysctl_value('hw.l2cachesize')}, "
            f"L3={sysctl_value('hw.l3cachesize')}"
        )
    )
    blocks.append(p("Broj NUMA node-ova: 1 (single-socket / UMA)"))
    blocks.append(p(f"RAM: {mem}"))
    blocks.append(p(f"Operativni sistem: {platform.platform()}"))
    blocks.append(p(f"Python: {sys.version.split()[0]}"))
    blocks.append(p(f"Rust: {run_cmd(['rustc', '--version'])}"))
    blocks.append(p(f"Cargo: {run_cmd(['cargo', '--version'])}"))
    blocks.append(p(f"Plotters: {parse_plotters_version()}"))

    blocks.append(p("2. Metodologija merenja", bold=True))
    blocks.append(
        p(
            "Za svaku kombinaciju parametara (broj jezgara, velicina problema, tip skaliranja) "
            "program je izvrsavan 30 puta."
        )
    )
    blocks.append(p("Racunati su srednje vreme, standardna devijacija i broj outlier-a (IQR metoda)."))
    blocks.append(p("Strong scaling: S_strong = T(1) / T(p)."))
    blocks.append(p("Weak scaling: S_weak = p * T(1) / T(p) (Gustafson skalirano ubrzanje)."))
    blocks.append(p("Strong scaling: fiksna velicina problema."))
    blocks.append(p("Weak scaling: posao raste proporcionalno broju jezgara."))

    blocks.append(p("3. Jako skaliranje (Strong Scaling)", bold=True))
    blocks.append(p("3.1 Opis eksperimenta", bold=True))
    blocks.append(p("Menja se samo broj jezgara: 1, 2, 4, 8."))

    blocks.append(p("3.2 Rezultati - Python", bold=True))
    py_strong_rows = [
        [alg, str(c), f"{avg:.6f}", f"{sd:.6f}", str(out), f"{sp:.6f}"]
        for alg, c, avg, sd, out, sp in support_rows(idx, "python", "strong")
    ]
    blocks.append(table(["Algorithm", "Cores", "Avg time (s)", "Std dev", "Outliers", "Speedup"], py_strong_rows))

    blocks.append(p("3.3 Amdahl analiza - Python", bold=True))
    py_analysis = [
        [alg, f"{f_seq:.2f}", f"{f_par:.2f}", f"{s8:.4f}", ("inf" if s_inf == float("inf") else f"{s_inf:.4f}")]
        for alg, f_seq, f_par, s8, s_inf in strong_analysis_rows(idx, "python")
    ]
    blocks.append(table(["Algorithm", "f_seq (%)", "f_par (%)", "Amdahl S(8)", "Amdahl S(inf)"], py_analysis))

    blocks.append(p("3.4 Rezultati - Rust", bold=True))
    rust_strong_rows = [
        [alg, str(c), f"{avg:.6f}", f"{sd:.6f}", str(out), f"{sp:.6f}"]
        for alg, c, avg, sd, out, sp in support_rows(idx, "rust", "strong")
    ]
    blocks.append(table(["Algorithm", "Cores", "Avg time (s)", "Std dev", "Outliers", "Speedup"], rust_strong_rows))

    blocks.append(p("3.5 Amdahl analiza - Rust", bold=True))
    rust_analysis = [
        [alg, f"{f_seq:.2f}", f"{f_par:.2f}", f"{s8:.4f}", ("inf" if s_inf == float("inf") else f"{s_inf:.4f}")]
        for alg, f_seq, f_par, s8, s_inf in strong_analysis_rows(idx, "rust")
    ]
    blocks.append(table(["Algorithm", "f_seq (%)", "f_par (%)", "Amdahl S(8)", "Amdahl S(inf)"], rust_analysis))

    blocks.append(p("4. Slabo skaliranje (Weak Scaling)", bold=True))
    blocks.append(p("4.1 Opis eksperimenta", bold=True))
    blocks.append(p("Posao raste proporcionalno broju jezgara da posao po jezgru ostane priblizno konstantan."))

    blocks.append(p("4.2 Rezultati - Python", bold=True))
    py_weak_rows = [
        [alg, str(c), f"{avg:.6f}", f"{sd:.6f}", str(out), f"{sp:.6f}"]
        for alg, c, avg, sd, out, sp in support_rows(idx, "python", "weak")
    ]
    blocks.append(table(["Algorithm", "Cores", "Avg time (s)", "Std dev", "Outliers", "Speedup"], py_weak_rows))

    blocks.append(p("4.3 Rezultati - Rust", bold=True))
    rust_weak_rows = [
        [alg, str(c), f"{avg:.6f}", f"{sd:.6f}", str(out), f"{sp:.6f}"]
        for alg, c, avg, sd, out, sp in support_rows(idx, "rust", "weak")
    ]
    blocks.append(table(["Algorithm", "Cores", "Avg time (s)", "Std dev", "Outliers", "Speedup"], rust_weak_rows))

    blocks.append(p("4.4 Gustafson-ov zakon", bold=True))
    theorem_rows = []
    for language in ["python", "rust"]:
        for algorithm in ["bfs", "dfs"]:
            f = estimate_f(speedups_for(idx, language, "weak", algorithm), "weak")
            if f is None:
                theorem_rows.append([language.upper(), algorithm.upper(), "N/A", "N/A"])
            else:
                theorem_rows.append(
                    [language.upper(), algorithm.upper(), f"{f*100.0:.2f}", f"{gustafson_speedup(8, f):.4f}"]
                )
    blocks.append(table(["Language", "Algorithm", "f_seq weak (%)", "Gustafson S(8)"], theorem_rows))

    blocks.append(p("5. Poredjenje Python i Rust implementacije", bold=True))
    comparison_rows = []
    for alg in ["bfs", "dfs"]:
        comparison_rows.append(
            [
                alg.upper(),
                f"{max_speedup(idx, 'python', 'strong', alg):.4f}",
                f"{max_speedup(idx, 'rust', 'strong', alg):.4f}",
                f"{max_speedup(idx, 'python', 'weak', alg):.4f}",
                f"{max_speedup(idx, 'rust', 'weak', alg):.4f}",
            ]
        )
    blocks.append(
        table(
            ["Algorithm", "Python strong max", "Rust strong max", "Python weak max", "Rust weak max"],
            comparison_rows,
        )
    )

    blocks.append(p("6. Uticaj hardverske arhitekture", bold=True))
    blocks.append(
        p(
            "Skaliranje je ograniceno overhead-om koordinacije (procesi/niti) i memorijskim podsistemom "
            "(propusni opseg i deljeni cache), posebno kod memory-bound obrazaca."
        )
    )

    blocks.append(p("7. Zakljucak", bold=True))
    blocks.append(
        p(
            "Izvestaj pokriva strong i weak eksperimente za Python i Rust, sa tabelama "
            "srednjeg vremena, standardne devijacije, outlier-a i teorijskih granica."
        )
    )

    document_xml = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\">"
        "<w:body>"
        f"{''.join(blocks)}"
        "<w:sectPr><w:pgSz w:w=\"11906\" w:h=\"16838\"/><w:pgMar w:top=\"1440\" w:right=\"1440\" "
        "w:bottom=\"1440\" w:left=\"1440\" w:header=\"708\" w:footer=\"708\" w:gutter=\"0\"/></w:sectPr>"
        "</w:body></w:document>"
    )

    content_types_xml = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<Types xmlns=\"http://schemas.openxmlformats.org/package/2006/content-types\">"
        "<Default Extension=\"rels\" ContentType=\"application/vnd.openxmlformats-package.relationships+xml\"/>"
        "<Default Extension=\"xml\" ContentType=\"application/xml\"/>"
        "<Override PartName=\"/word/document.xml\" "
        "ContentType=\"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml\"/>"
        "</Types>"
    )

    rels_xml = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
        "<Relationship Id=\"rId1\" "
        "Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument\" "
        "Target=\"word/document.xml\"/>"
        "</Relationships>"
    )

    with zipfile.ZipFile(REPORT_DOCX_PATH, "w", compression=zipfile.ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", content_types_xml)
        docx.writestr("_rels/.rels", rels_xml)
        docx.writestr("word/document.xml", document_xml)

    return REPORT_DOCX_PATH.exists()


def build_report(summaries: List[Summary]) -> str:
    idx = index_summaries(summaries)

    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    os_info = platform.platform()
    py_version = sys.version.split()[0]
    rustc_version = run_cmd(["rustc", "--version"])
    cargo_version = run_cmd(["cargo", "--version"])

    hw = parse_system_profiler_hardware()
    cpu_model = hw.get("chip", sysctl_value("machdep.cpu.brand_string"))
    core_line = hw.get("total number of cores", "N/A")
    physical = core_line.split("(")[0].strip() if core_line != "N/A" else sysctl_value("hw.physicalcpu")
    logical = sysctl_value("hw.logicalcpu")
    if logical == "N/A" and physical != "N/A":
        logical = physical
    freq = sysctl_value("hw.cpufrequency")
    l1i = sysctl_value("hw.l1icachesize")
    l1d = sysctl_value("hw.l1dcachesize")
    l2 = sysctl_value("hw.l2cachesize")
    l3 = sysctl_value("hw.l3cachesize")
    mem = bytes_to_gib_str(sysctl_value("hw.memsize"))
    if mem == "N/A":
        mem = hw.get("memory", "N/A")
    plotters = parse_plotters_version()
    sw_vers = run_cmd(["sw_vers"])

    return f"""# NTP Eksperimentalni Izvestaj

Generisano: {now}

## 1. Tehnicki detalji sistema

- Model procesora: {cpu_model}
- Fizicka/logicka jezgra: {physical}/{logical}
- Nominalni takt (hw.cpufrequency): {freq}
- Cache organizacija: L1i={l1i}, L1d={l1d}, L2={l2}, L3={l3}
- NUMA node-ovi: 1 (single-socket/UMA okruzenje)
- RAM: {mem}
- Operativni sistem: {os_info}
- Dodatni OS detalji (`sw_vers`):

```text
{sw_vers}
```

## 2. Softversko okruzenje

- Python: {py_version}
- Rust: {rustc_version}
- Cargo: {cargo_version}
- Plotters (Rust): {plotters}
- Python biblioteke: standardna biblioteka (`multiprocessing`, `csv`, `statistics`, `time`)

## 3. Metodologija

- Svaka kombinacija parametara je pokretana 30 puta (`RUNS=30`).
- Outlier-i su detektovani IQR metodom (`Q1 - 1.5*IQR`, `Q3 + 1.5*IQR`).
- Jako skaliranje: velicina problema je fiksna po broju jezgara.
- Slabo skaliranje:
  - Python: `num_nodes = BASE_NODES * cores`, `num_edges = BASE_EDGES * cores`, a za DFS i `start_nodes = BASE_STARTS * cores`.
  - Rust: `nodes = base_nodes * cores`, `starts = base_starts * cores`, `degree` ostaje konstantan.
  - Time je posao po jezgri odrzan priblizno konstantnim.

## 4. Procena sekvencijalnog i paralelnog dela + teorijski maksimumi

- Za strong scaling koristi se `S_strong(p)=T(1)/T(p)` i Amdahl inverzna relacija za procenu `f_seq,strong`.
- Za weak scaling koristi se `S_weak(p)=p*T(1)/T(p)` i Gustafson inverzna relacija za procenu `f_seq,weak`.
- Na osnovu toga se racunaju teorijske vrednosti za 8 jezgara:

- Amdahl: `S(p) = 1 / (f + (1-f)/p)`
- Gustafson: `S(p) = p - f*(p-1)`

{theorem_table_md(idx)}

## 5. Grafikoni i potporne tabele

### 5.1 Python strong scaling (Amdahl)

![python strong](plots/python_strong_speedup.png)

{support_table_md(idx, "python", "strong")}

### 5.2 Rust strong scaling (Amdahl)

![rust strong](plots/rust_strong_speedup.png)

{support_table_md(idx, "rust", "strong")}

### 5.3 Python weak scaling (Gustafson)

![python weak](plots/python_weak_speedup.png)

{support_table_md(idx, "python", "weak")}

### 5.4 Rust weak scaling (Gustafson)

![rust weak](plots/rust_weak_speedup.png)

{support_table_md(idx, "rust", "weak")}

## 6. Napomena o reproduktivnosti

- Benchmark CSV fajlovi se pri svakom pokretanju resetuju (nema mesanja starih/novih merenja).
- Vizualizacija koristi apsolutne putanje relativne na root repozitorijuma, pa se sva 4 grafika generisu bez obzira iz kog direktorijuma se pokrece.
"""


def main() -> int:
    summaries = collect_summaries()
    if not summaries:
        print("No summary rows found. Run benchmarks first.")
        return 1

    content = build_report(summaries)
    REPORT_PATH.write_text(content, encoding="utf-8")
    docx_ok = write_docx_report(summaries)

    print(f"Report generated: {REPORT_PATH}")
    if docx_ok:
        print(f"DOCX generated: {REPORT_DOCX_PATH}")
    else:
        print("DOCX generation failed (textutil unavailable or conversion error).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
