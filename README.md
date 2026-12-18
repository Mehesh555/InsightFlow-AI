# InsightFlow AI — Autonomous Data Analyst Agent

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40+-FF4B4B?style=flat&logo=streamlit&logoColor=white)](https://streamlit.io)
[![Plotly](https://img.shields.io/badge/Plotly-6.0+-3F4F75?style=flat&logo=plotly&logoColor=white)](https://plotly.com)
[![Code style](https://img.shields.io/badge/Code%20Style-Production%20Grade-10B981?style=flat)](https://github.com)
[![Tests](https://img.shields.io/badge/Pytest-40%2F40%20Passing-success)](https://pytest.org)

**InsightFlow AI** is a production-grade, autonomous data analytics web application. Upload any tabular dataset (`.csv`, `.xlsx`, `.xls`) or load one of the built-in benchmark datasets, and InsightFlow AI automatically profiles structure, evaluates data health, computes grounded KPIs, recommends and generates interactive charts, extracts evidence-backed statistical insights, answers plain-English questions, and compiles executive PDF and multi-sheet Excel reports — **all without requiring manual chart configuration or inventing numbers**.

---

## 🌟 Key Capabilities

### 1. Universal Tabular Ingestion & Validation
- **Formats**: Drag-and-drop CSV, XLSX, and XLS support.
- **Excel Multi-Sheet Inspector**: Automatically detects workbooks with multiple worksheets and presents a sheet selector.
- **Encoding & Safety**: Auto-detects UTF-8, Latin-1, CP1252, ISO-8859-1 encodings; validates file size and structure before loading.
- **Duplicate Column Disambiguation**: Safely renames duplicate headers (`col`, `col_2`, `col_3`) without data loss.
- **Strictly Schema-Agnostic**: Makes **zero hardcoded assumptions** about column names (never assumes columns are named `sales`, `revenue`, `date`, or `customer`). Fully capable of analyzing obscure synthetic telemetry, pure categorical surveys, or sensor feeds.
- **Pre-analysis Preview**: Displays dataset dimensions, memory footprint, column role classification, missing percentages, and first 15 rows.

### 2. Automated Data Quality & Interactive Cleaning Studio
- **Holistic Quality Score (0–100%)**: Weighted algorithmic scoring reflecting missing cells, duplicate records, zero-variance columns, outliers, and category formatting flaws.
- **Anomaly & Issue Detection**:
  - Missing value counts and severity grading per dimension.
  - Exact duplicate row identification.
  - Constant (zero-variance) column isolation.
  - Numeric outliers detected using $1.5 \times \text{IQR}$ and $3.0\sigma$ Z-score methods.
  - Categorical inconsistencies (whitespace padding, casing variations like `active` vs `Active`).
- **Interactive, Non-Destructive Cleaning Studio**:
  - Remove duplicate rows.
  - Drop constant columns.
  - Impute missing values via Median, Mean, Mode, Forward Fill, or Row Deletion.
  - Winsorize (cap) or drop statistical outliers.
  - Standardize text casing (Title Case, Lowercase, Uppercase, Trim).
  - Cast column data types (Numeric, Datetime, String, Category).
- **Preview Before Apply & Session Rollback**: Every transformation is previewed with before/after row counts and impact telemetry. Full session audit trail with single-step **Undo** and **Revert to Raw Data**.

### 3. Multi-Agent Analytical Workflow
An orchestrated pipeline of specialized, deterministic Python modules:
```
  [Uploaded File]
         │
         ▼
 1. Profiling Agent  ────────► Classifies semantic roles & distribution statistics
         │
         ▼
 2. Quality Agent    ────────► Evaluates hygiene, missingness, duplicates, outliers
         │
         ▼
 3. Analysis Agent   ────────► Computes correlations, group-bys, time-series, anomalies
         │
         ▼
 4. KPI Engine       ────────► Synthesizes 4-8 grounded KPI scorecards with formulas
         │
         ▼
 5. Chart Engine     ────────► Recommends & styles optimal Plotly figures (Dark/Light)
         │
         ▼
 6. Insight Agent    ────────► Generates executive narrative, evidence, & caveats
         │
         ▼
 7. Question Agent   ────────► Executes safe queries for "Ask Your Data"
         │
         ▼
 8. Report Agent     ────────► Exports Executive PDF, Excel Workbook, and CSVs
```

### 4. Dynamic KPI Scorecards
- Computes **4 to 8 relevant KPI cards** dynamically based on dataset topology:
  - *Volume & Entities*: Total records, distinct entities.
  - *Aggregation Metrics*: Cumulative totals, arithmetic averages, medians, dispersion (Coefficient of Variation).
  - *Chronological Performance*: Period-over-period growth rate (% delta between longitudinal windows) when dates are present.
  - *Category Leaders*: Leading category, volume, and percentage share of primary measure.
  - *Data Hygiene*: Overall completeness rate and quality score.
- **No Fabricated Data**: Every KPI card provides a transparent formula tooltip (e.g. `SUM(revenue) = 142,500.00`) and clear period comparison badges.

### 5. Interactive Visualizations & Custom Studio
- Fully responsive Plotly figures styled with modern BI palettes (Dark Mode & Light Mode support).
- Automatically recommended visualizations:
  - **Bar Charts**: Sorted category ranking against primary metrics.
  - **Line Charts**: Chronological trends with moving-average trendlines.
  - **Histograms**: Continuous metric distributions with marginal box plots.
  - **Box Plots**: Outlier spread across categorical groups.
  - **Scatter Plots**: Highest-correlated feature pairs with OLS trendlines.
  - **Donut Charts**: Composition breakdowns for low-cardinality dimensions.
  - **Correlation Heatmaps**: Interactive feature dependency matrices.
- **Custom Chart Studio**: Build your own charts by choosing chart type, X-axis, Y-axis, color grouping, and aggregation function (`sum`, `mean`, `median`, `count`, `min`, `max`).

### 6. Interactive Data Explorer & Dynamic Slicing
- Searchable and sortable data table with instant text filtering across string columns.
- Dynamic global filter bar:
  - Date range slider.
  - Multi-select category filters.
  - Numeric min-max range sliders.
- **Reactive Synchrony**: All KPI cards, charts, and tables update dynamically from the active filtered slice.

### 7. "Ask Your Data" — Grounded Conversational Q&A
- Natural language query interface supporting queries like:
  - *"Which department has the highest average salary?"*
  - *"Show the trend of revenue over time"*
  - *"What are the most significant outliers in the dataset?"*
  - *"What is the correlation between age and experience?"*
  - *"Which records contain missing values?"*
  - *"Compare the top five categories"*
- **Zero Hallucinations Guarantee**:
  - Parses intent and matches referenced columns using fuzzy string similarity.
  - Runs calculations directly through safe, predefined Python analytical tools.
  - Never uses `eval()` or `exec()` on user input.
  - Returns calculated figures, plain-English explanation, mathematical formula, and an interactive Plotly chart.
- **Offline Fallback**: Operates 100% offline without any API key. If an OpenAI, Anthropic, or Gemini key is configured in `.env`, users can optionally enable LLM-enhanced narrative summaries while calculations remain strictly deterministic.

### 8. Stakeholder-Ready Reports & Exports
- **Executive PDF Report**: Built via `ReportLab` with cover header, metadata table, quality scorecard, KPI summary, executive narrative, and key discoveries.
- **Multi-Sheet Excel Workbook**: Built via `OpenPyXL` with styled sheets:
  1. *Executive Summary & KPIs*
  2. *Data Quality & Column Schema*
  3. *Numeric Descriptive Statistics*
  4. *Active Data Records*
- **CSV Data Extract**: One-click download of the active cleaned or filtered records.

---

## 🗂️ Project Architecture

```
insightflow-ai/
├── app.py                      # Streamlit application entrypoint & routing
├── requirements.txt            # Locked package dependencies
├── .env.example                # Template for environment configuration
├── .gitignore                  # Git ignore rules
├── README.md                   # Complete documentation
│
├── .streamlit/
│   └── config.toml             # Streamlit server & modern dark theme styling
│
├── config/
│   ├── __init__.py
│   └── settings.py             # Global constants, thresholds, & env loader
│
├── core/
│   ├── __init__.py
│   ├── file_loader.py          # CSV & Excel loader, sheet parser, type inference
│   ├── validators.py           # File size, extension, column, & dataframe validation
│   ├── data_cleaner.py         # Quality report engine & reversible transformations
│   ├── metrics.py              # Dynamic KPI card generator & zero-division safety
│   ├── analysis_tools.py       # Safe deterministic aggregations, ANOVA, correlations
│   ├── chart_builder.py        # Publication-ready Plotly visualization generator
│   └── export_manager.py       # PDF (ReportLab) & Excel (OpenPyXL) compilation
│
├── agents/
│   ├── __init__.py
│   ├── orchestrator.py         # Central coordinator running multi-agent workflow
│   ├── profiling_agent.py      # Structural dimensions & role classifier
│   ├── quality_agent.py        # Data hygiene scoring & remediation preview
│   ├── analysis_agent.py       # Inter-feature correlations & group-by sweeps
│   ├── kpi_agent.py            # Grounded KPI scorecard synthesizer
│   ├── chart_agent.py          # Visual recommender & layout architect
│   ├── insight_agent.py        # Narrative executive summary & caveat generator
│   ├── question_agent.py       # "Ask Your Data" intent parser & executor
│   └── report_agent.py         # PDF & Excel export coordinator
│
├── components/
│   ├── __init__.py
│   ├── sidebar.py              # Sidebar navigation, dataset status, & agent monitor
│   ├── kpi_cards.py            # Responsive KPI card grid with formula popups
│   ├── charts.py               # Visual rendering & Custom Chart Studio
│   ├── filters.py              # Dynamic multi-dimensional filter bar
│   └── insight_panels.py       # Executive callout cards & clickable inquiry chips
│
├── views/
│   ├── __init__.py
│   ├── upload_view.py          # Upload drag-and-drop & sample dataset loader
│   ├── dashboard_view.py       # Executive overview, KPIs, & reactive charts
│   ├── data_quality_view.py    # Health diagnostics & interactive cleaning studio
│   ├── explore_view.py         # Data table, column picker, & custom charts
│   ├── insights_view.py        # Evidence-backed findings & anomaly deep dive
│   ├── ask_data_view.py        # Conversational Q&A interface
│   └── reports_view.py         # 1-click PDF, Excel, and CSV report generator
│
├── utils/
│   ├── __init__.py
│   ├── formatting.py           # Currency, number, percentage, & delta formatters
│   └── logging_config.py       # Structured logger with secret redaction
│
├── sample_data/
│   ├── sales_transactions.csv            # Retail orders with revenue, profit, discounts
│   ├── employee_records.csv              # Workforce HR data with salaries & experience
│   ├── healthcare_clinic.csv             # Hospital waiting times, triage, & satisfaction
│   ├── dirty_marketing_leads.csv         # Dirty data with missing cells & duplicates
│   ├── numeric_sensor_metrics.csv        # Purely numeric IoT sensor feeds
│   ├── customer_feedback_categorical.csv # Purely categorical customer sentiment
│   └── complex_telemetry_unusual_names.csv# Obscure synthetic telemetry columns
│
└── tests/
    ├── __init__.py
    ├── test_file_loader.py          # CSV/Excel, encoding, & duplicate header tests
    ├── test_data_cleaner.py         # Quality scoring & transformation tests
    ├── test_metrics.py              # KPI calculation & zero-division safety tests
    ├── test_analysis_tools.py       # Stats, correlations, & time-series tests
    ├── test_validators.py           # File & dataframe structural validation tests
    ├── test_agents.py               # Multi-agent orchestrator & Q&A intent tests
    ├── test_exports.py              # PDF, Excel, & CSV export verification tests
    └── test_end_to_end_samples.py   # Full pipeline verified on all 7 sample datasets
```

---

## 🛠️ Technology Stack

| Component | Library / Tool | Purpose |
|---|---|---|
| **Frontend UI** | `Streamlit 1.40+` | Polished web interface with responsive layouts and custom CSS |
| **Backend & Compute** | `Python 3.11+` | Core agent runtime and analytical orchestration |
| **Data Manipulation** | `Pandas 2.2+`, `NumPy 2.0+` | High-performance tabular ingestion and transformations |
| **Data Visualizations** | `Plotly Express` & `Graph Objects` | Responsive, interactive charts with custom BI themes |
| **Statistical Analysis** | `SciPy 1.13+`, `Scikit-Learn` | Pearson/Spearman correlations, ANOVA, Z-scores, linear fits |
| **Excel Processing** | `OpenPyXL 3.1+`, `XlsxWriter`, `Xlrd` | Multi-sheet Excel workbook reading and styled generation |
| **Executive Reports** | `ReportLab 4.1+` | Publication-ready executive PDF document compilation |
| **Configuration** | `python-dotenv` | Secure environment variable handling |
| **Testing** | `Pytest 8.0+` | 40 unit and integration tests across 8 test suites |

---

## 🚀 Installation & Windows Setup Guide

Follow these exact steps in **Windows PowerShell** to set up a virtual environment and launch InsightFlow AI.

### Step 1: Open PowerShell and Navigate to the Project Directory
```powershell
cd C:\Users\mehes\.gemini\antigravity\scratch\insightflow-ai
```

### Step 2: Create a Virtual Environment
```powershell
py -3.11 -m venv venv
```

### Step 3: Activate the Virtual Environment
```powershell
.\venv\Scripts\Activate.ps1
```
*(If script execution is disabled on your system, enable it temporarily for the current process:)*
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\venv\Scripts\Activate.ps1
```

### Step 4: Install Dependencies
```powershell
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

### Step 5: (Optional) Configure Environment Variables
Copy the example environment configuration:
```powershell
Copy-Item .env.example .env
```
Open `.env` in any text editor to configure optional LLM API keys (e.g., `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY`). **Note:** The application operates 100% offline with full feature parity if no API keys are provided.

---

## 🏃 How to Run the Application

With your virtual environment active, launch the Streamlit app:
```powershell
py -m streamlit run app.py
```

Streamlit will print the local server URL:
```
  Local URL: http://localhost:8501
```
Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## 🧪 Running Automated Tests

InsightFlow AI includes **40 automated tests** covering every layer:
- File ingestion, encoding fallbacks, and multi-sheet Excel inspection.
- Quality score penalties and non-destructive transformations.
- KPI formula accuracy, growth rate calculation, and zero-division guards.
- Descriptive statistics, correlation matrices, and time-series trends.
- Natural language intent classification and safe execution.
- PDF and Excel export validity.
- **End-to-end pipeline execution across all 7 benchmark datasets**.

Run pytest from the project root:
```powershell
py -m pytest -v
```

Expected output:
```
======================= 40 passed in 6.71s =======================
```

---

## 💡 Example Questions for "Ask Your Data"

Test the conversational interface on the sample datasets:

1. **High/Low Extremes**:
   - *"Which department has the highest average salary?"*
   - *"What product generated the highest revenue?"*
   - *"Which region had the lowest profit?"*
2. **Longitudinal Trends**:
   - *"Show the trend of revenue over time"*
   - *"What is the historical trajectory of appointments?"*
3. **Statistical Relationships**:
   - *"What is the correlation between salary and experience?"*
   - *"Show the relationship between temperature and vibration"*
4. **Data Hygiene & Outliers**:
   - *"Which records contain missing values?"*
   - *"Are there any outliers in waiting time?"*
5. **Comparative Segmentations**:
   - *"Compare the top five categories by revenue"*
   - *"Show the distribution of employee ages"*

---

## ⚖️ Methodological Limitations & Future Roadmap

- **Causality**: Correlations identified by the agent reflect statistical associations, not proven causal mechanisms. Domain knowledge is required to establish causation.
- **Forecasting Scope**: Linear regression and moving averages provide trajectory indications; for complex non-linear seasonality, future releases will integrate Prophet or ARIMA models.
- **Extremely Large Files (>500MB)**: In-memory Pandas processing is optimized for datasets up to ~100MB. For billion-row datasets, future versions can connect to DuckDB or Polars backends.

---

## 📄 License
MIT License. Built with ❤️ for autonomous data intelligence.
