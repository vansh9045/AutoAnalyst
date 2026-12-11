# AutoAnalyst

A local, general-purpose business data analysis app built with Python, Streamlit, pandas, Plotly, SQLite, scikit-learn, openpyxl and pytest. No API key is required. Upload your own CSV or XLSX, discover its columns, choose a task, inspect calculations and export reproducible results.

## Windows / VS Code

Open this folder in VS Code and select **Terminal → New Terminal → PowerShell**. Dependencies are already installed in `.venv` in this workspace.

Restart the existing installation:

```powershell
cd "C:\Users\vansh\OneDrive\Desktop\data project"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open **http://127.0.0.1:8501**. Stop a foreground server with Ctrl+C. No environment activation or PowerShell execution-policy change is needed.

Fresh setup on another Windows computer with Python 3.12 or newer:

```powershell
cd "C:\Users\vansh\OneDrive\Desktop\data project"
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\create_demos.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If `ensurepip` fails and `uv` is available (as on this machine), install into the created environment with:

```powershell
uv pip install --cache-dir .uv-cache --python .venv\Scripts\python.exe -r requirements.txt
```

`requirements-lock.txt` records the exact tested environment (Python 3.14.4 on Windows). Use it instead of `requirements.txt` for those exact package versions. VS Code interpreter and F5 launch settings are included; install Microsoft's Python and Python Debugger extensions if needed.

## Workflow

### Guided dashboard and Excel Studio

The interface now opens on **Overview**, with a dark navy/teal theme, record and completeness cards, category charts, numeric histograms and missing-value charts. The empty upload screen offers a three-step walkthrough, and each task includes a first-time-user guide. Charts use the uploaded data; no sample metrics are mixed into your results.

**Excel Studio** demonstrates these spreadsheet skills:

- **Pivot tables:** select row/column fields and count, sum, average or median. Inspect the table and heatmap, then save the result to the exported workbook. Unknown totals remain blank.
- **Calculated columns:** add, subtract, multiply or divide two numeric fields with a preview and confirmation. Division by zero becomes missing. Changes use the existing cleaning history and undo mechanism.
- **Sort and filter:** search a column using literal text, choose ascending/descending order and visible columns, then save the table view without modifying source data.

Good next extensions for a portfolio are validated lookup-table joins (XLOOKUP-style), multi-file append with schema checks, conditional-formatting rules and saved report templates. These are suggestions, not implemented features. The redesigned version passes **15 automated tests**; visual appearance has not been manually verified in a browser.

1. Upload CSV/XLSX or select a fictional demo. Select an Excel sheet. Both paths use `activate()` → `load_file()`; there is no special demo calculation logic.
2. Understand shows rows, types, missing/unique counts and exact duplicates. Original strings are retained. Correct types with a preview and explicitly choose month-first/day-first dates. Assign ID, category, date and measure roles for your schema; analysis controls allow any appropriate column independently.
3. Go directly to Explore, Clean, Dashboard, Ask Questions or Export. Cleaning is optional. Text-only files support counts, distinct counts, percentages and category charts.
4. Cleaning requires a reviewed preview and confirmation. Undo restores data/history and invalidates derived results. Category standardization trims and case-folds labels. Outliers are IQR flags, never removed automatically. Explicit fill values require a business justification from the user.
5. Cleaning Lab hides 20% of known values per numeric column with seed 42. It compares mean, median and standardized KNN using normalized MAE/RMSE; scaling excludes held-out values. It recommends the lowest RMSE on this trial and never fills the dataset.
6. Explore selects grouping, aggregation, measures, filters, date range and top-N. Percentages include numerator and denominator before top-N selection. The table, chart, filters and metric definition are visible together. Distinct counts omit missing values; row counts include them; sums of wholly missing groups remain missing.
7. Dashboard adds monthly sums and period change, monthly customer cohorts, RFM and forecasting. RFM frequency counts rows, so use one row per transaction. Cohorts use the first observed date in the filtered data; this may differ from actual acquisition. Forecasts require 12 consecutive known monthly totals. Expanding-window one-step backtests compare a linear trend with a last-month baseline using MAE, then forecast three months with the winner.
8. Ask Questions supports guided `total Amount by Department`, `average Amount by Department`, `count rows by Category`, and `distinct count CustomerID by Region`. Unsupported/ambiguous grammar asks for clarification. Review SQL, then execute. SQLite is an ephemeral in-memory database with a read-only authorizer, instruction budget and result limit. SQL queries operate on current data, independently of Explore filters.
9. Export cleaned CSV, a workbook (current/original data, results, history and provenance), a short PDF and optional provenance JSON. Each saved analysis records its filters, definition and SQL. Mutating data or changing uploads invalidates previous results.

## Fictional demo checks

| File | Selection | Expected result |
| --- | --- | --- |
| `demo_data/sales.xlsx` | Orders; Sum Revenue by Region | North 250, South 250 |
| `demo_data/expenses.csv` | Sum Amount by Department | IT 2000, HR 300 |
| `demo_data/tickets.csv` | Count by Category | Billing 2, Login 1 |
| `demo_data/monthly.csv` | Convert Date to Date, then Dashboard forecast | 30 monthly observations for backtesting |

## Structure

```text
app.py                     Streamlit interface and session orchestration
autoanalyst/data.py         Import, inference, profiles, snapshots and undo
autoanalyst/analysis.py     Filters, aggregation and monthly comparisons
autoanalyst/cleaning.py     Cleaning previews and masked imputation experiment
autoanalyst/advanced.py     Cohort retention, RFM and forecast backtests
autoanalyst/questions.py    Guided grammar, optional LLM and SQLite sandbox
autoanalyst/export.py       Workbook, CSV sanitization and PDF generation
scripts/create_demos.py    Fictional sample generator
tests/                     Integration, feature/security and Streamlit tests
demo_data/                 Ready-to-upload files
INTERVIEW_DEMO.md           Three-minute Hinglish walkthrough
```

## Optional LLM configuration

The default app makes no LLM calls. For a provider offering an OpenAI-compatible chat-completions JSON interface, set these environment variables before starting Streamlit:

```powershell
$env:AUTOANALYST_LLM_URL = "https://YOUR-PROVIDER/chat/completions"
$env:AUTOANALYST_LLM_KEY = "YOUR-KEY"
$env:AUTOANALYST_LLM_MODEL = "YOUR-MODEL"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The UI requires consent to send the question and column names/types. It does not send data rows. The suggestion is shown for review and goes through the same read-only SQL restrictions. Never commit credentials. Provider availability, JSON compliance and semantic correctness require verification; the user must inspect generated SQL.

## Validation and limitations

Validated on this Windows workspace: **13 tests passed** (final run: 4.77 seconds). The running server returned **HTTP 200 / `ok`** from `http://127.0.0.1:8501/_stcore/health`.

Run `.\.venv\Scripts\python.exe -m pytest -q`. Tests check independent pandas totals for sales/expenses, text-only analysis, leading-zero string IDs, upload changes, undo, exported workbook values, PDF creation, cleaning, date ambiguity, percentages, filters, SQL restrictions, guided clarification, imputation isolation, retention, RFM, forecasting and Streamlit task navigation.

- Tests exercise actual file bytes through the production import path and simulated Streamlit demo controls. Native browser file-picker gestures and downloaded-file dialogs have not been automated.
- Optional live LLM calls are untested because no credentials were supplied. No external service is necessary for core features.
- XLSX IDs stored as text preserve zeros. Excel numeric cells with display-only zero padding cannot reconstruct the original textual ID; store IDs as text before upload.
- CSV assumes UTF-8 and comma delimiters. Currency conversion assumes comma thousands separators and dot decimals; locale-specific formats need preprocessing. Unknown values are not silently treated as zero.
- Data, undo snapshots and SQL copies live in memory. Uploads are capped at 50 MB; this is a student/local application, not a large-data multi-user service. Session data is not saved across a server restart.
- The PDF is a short text report (first 20 rows per result), with standard-font Latin text support; the workbook retains full tables and Unicode. PDF charts and full multilingual fonts are not included.
- Forecasts are simple point estimates without uncertainty intervals, seasonality modelling or causal claims. Imputation scores come from one synthetic masking trial, not a guarantee for business missingness.
- Formula-like strings are prefixed with an apostrophe in spreadsheet exports. This intentionally changes those exported strings for spreadsheet safety.
- Schema roles are descriptive labels; analysis selectors remain explicit. Category standardization is trim/case-fold, not fuzzy matching or synonym merging.
