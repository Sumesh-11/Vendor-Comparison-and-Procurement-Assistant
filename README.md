# Vendor Comparison & Procurement Assistant

An interactive Streamlit and SQLite decision-support application built for medical administration vendor evaluation, cost projection, and multi-criteria procurement scoring.

## Project Overview

- **Client Case Context:** Company ABC evaluating medical administration vendors for Client XYZ (Manufacturing, 7,000 employees, New York, Self-Funded).
- **Core Capabilities:**
  1. **Client Overview Dashboard:** Displays population, funding structure, registered vendors, and core evaluation pillars.
  2. **Requirement Intake:** Captures client profile details and selection priorities (`Network Coverage`, `Low Administrative Fees`, `Low Network Disruption`, `Plan Design Flexibility`, `Network Discounts`, `Employee Experience`).
  3. **Vendor Management (CRUD):** Add, view, edit, and delete vendor proposals stored in a local SQLite database (`data/procurement.db`).
  4. **Interactive Vendor Decision Dashboard:** Real-time priority weight sliders, 1-year and 3-year total administrative cost modeling, Plotly visual comparisons (Score Breakdown, Cost vs. Network Trade-Off, Multi-Metric Radar), and CSV decision export.

## Prerequisites

- Python 3.9 or higher
- `pip` package manager

## Setup & Installation

1. Open a terminal inside the `Vendor_Procurement_Assistant` project folder.
2. *(Optional)* Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install the required Python libraries:
   ```powershell
   python -m pip install -r requirements.txt
   ```

## Running the Application

Start the main Streamlit dashboard:

```powershell
python -m streamlit run app.py
```

The application will automatically initialize `data/procurement.db` with baseline sample vendors on first launch and open in your default web browser at `http://localhost:8501`.
