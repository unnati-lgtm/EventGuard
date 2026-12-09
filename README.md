
# 🛡️ EventGuard
### Smart Event Registration Validation System

EventGuard is a Python-based data validation and duplicate detection system built using Streamlit, Pandas, Bloom Filter, and SQLite.

## Features

- Fast duplicate detection using Bloom Filter
- Rule-based registration validation
- Clean and quarantined data separation
- SQLite persistent database storage
- Interactive Streamlit dashboard
- Registration quality analytics
- Revenue analytics
- Excel and CSV dataset support
- Downloadable validation results

## Tech Stack

- Python
- Streamlit
- Pandas
- Plotly
- SQLite
- Bloom Filter

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR-USERNAME/EventGuard.git
cd EventGuard
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
streamlit run app.py
```

## Project Modules

- `app.py` – Streamlit dashboard and user interface
- `db.py` – SQLite database operations
- `filter_engine.py` – Data validation and duplicate detection

## Project Goal

EventGuard aims to improve event registration data quality by detecting duplicates, validating records, and storing suspicious entries separately for further analysis.

## Author

Developed as a Python Data Engineering and Data Quality project.
