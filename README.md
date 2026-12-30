# Intelligent Exam Seating Planner

A Flask-based web application for automated university examination seating arrangement, room-wise PDF chart generation, and faculty invigilation email automation.

This version replaces the original one-pass greedy placement with a **Q-learning-guided Adaptive Large Neighbourhood Search (QL-ALNS)** optimizer (`optimizer.py`) to minimize adjacent same-paper seating conflicts, accompanied by reproducible benchmarks and statistical evaluations.

---

## Features

- **QL-ALNS Seating Optimizer:** Replaces basic greedy placement with an anytime metaheuristic that iteratively improves room seating plans within a configurable time budget (`SEATING_TIME_LIMIT`, default: `5` seconds).
- **CSV Student Ingestion & Validation:** Parses uploaded student CSV files (`rollno`, `exam`), decodes branch and admission year from roll numbers, flags duplicates, and preserves individual subjects per student.
- **Exact-Layout PDF & CSV Export:** Generates printable landscape A4 room-wise seating PDFs (with branch/year summaries and invigilator signature lines) via ReportLab, plus a master `assignments.csv` download and ZIP export.
- **Faculty Invigilation Mail Portal:** Validates faculty CSV sheets (`faculty_id`, `faculty_name`, `branch`, `email`, `exam_date`, `exam_time`) and sends automated SMTP duty intimation emails using environment-configured credentials.
- **Reproducible Benchmark Suite:** Includes scripts in `benchmarks/` comparing the original greedy algorithm, an alternate-seat baseline, and QL-ALNS with significance testing and optimality checks.

---

## How the Algorithm Works

The original `/generate` pipeline used a single-pass greedy placement with no optimization step, which left significant same-paper adjacencies across rooms.

The new optimizer (`optimizer.py`) formulates exam seating as a combinatorial minimization problem over **same-paper neighboring pairs** with asymmetric adjacency weights:

| Adjacency Type | Weight | Rationale |
| :--- | :---: | :--- |
| **Side-by-side** (same row, adjacent column) | `20` | Highest visibility / copying risk |
| **Front / Back** (same column, adjacent row) | `4` | Moderate visibility risk |
| **Diagonal** | `1` | Lowest visibility risk |

> *Note: The `20 : 4 : 1` weights are configurable modeling assumptions and should be confirmed against your institution's exam cell policy.*

### Why QL-ALNS (and Not a Supervised Neural Network)?
- **No labeled training data:** There is no historical dataset of "optimal" seating plans to train a supervised neural network.
- **Online learning while solving:** **Adaptive Large Neighbourhood Search (ALNS)** repeatedly destroys (unseats) a subset of students and repairs (reseats) them to escape local optima. A lightweight **Q-learning** agent guides operator selection dynamically during the search based on observed cost improvements.

### Benchmark Results (1,660 Students)

Counts of neighboring pairs writing the **same paper** across different configurations:

| Method | Side-by-Side | Front / Back | Diagonal |
| :--- | :---: | :---: | :---: |
| Original Greedy | 363 | 350 | 1,090 |
| Simple Alternate-Seat Pattern | 0 | 0 | 660 |
| **QL-ALNS (35 rooms)** | **0** | **0** | **~461** |
| **QL-ALNS (38 rooms)** | **0** | **0** | **~304** |

### Research Notes & Honest Evaluation
- **Search vs. Learning Effect:** Most of the conflict reduction comes from the **ALNS search** itself. Against the exact same ALNS search using random operator selection, Q-learning was clearly superior on only **1 of 4 test cases** (by ~2%). Do not claim Q-learning is generally superior across all instances.
- **Novelty:** QL-ALNS is an established hybrid metaheuristic in the literature (including deep RL variants). The primary contribution here is applying, engineering, and empirically evaluating it for university exam seating.
- **Bug Fixes Included:**
  - Fixed a subject-overwrite bug where students in the same class writing different papers had their subjects overwritten.
  - Fixed a placement bug where 2 students could remain unseated despite sufficient room capacity.

For full methodology, statistical significance tests, limitations, and reproduction commands, see [`RESEARCH_NOTES.md`](RESEARCH_NOTES.md).

---

## Project Structure

```text
Intelligent-Exam-Seating-Planner/
├── app.py                   # Flask app, routes (/generate, /faculty, wizard), PDF/CSV wiring
├── optimizer.py             # QL-ALNS seating optimization engine
├── faculty_mail.py          # Standalone faculty invigilation mail portal
├── data_manager.py          # Room, subject, and student series persistence
├── pdf_generator.py         # Room PDF chart generator
├── benchmarks/
│   ├── original_greedy.py   # Legacy greedy baseline
│   ├── run_benchmark.py     # Benchmark runner across test cases
│   ├── check_optimality.py  # Optimality / lower-bound checks
│   ├── significance.py      # Statistical significance tests
│   └── results.csv          # Recorded benchmark outputs
├── templates/               # HTML templates (step1, index, dashboard, rooms, wizard, etc.)
├── static/                  # CSS, logo, and generated CSV/PDF/ZIP outputs
├── RESEARCH_NOTES.md        # Methodology, significance tests, limitations
├── requirements.txt         # Python dependencies
└── vercel.json              # Vercel deployment configuration
```
## 🚀 Live Demo

**Try the application:** [Intelligent Exam Seating Planner](https://intelligent-exam-seating-planner.vercel.app)



