# E-Commerce Catalog AI Auditor

*[Read in Spanish](README.es.md)*

A modular Python pipeline that deterministically validates e-commerce automotive/motorcycle parts catalog data and performs semantic auditing with Gemini using structured outputs (`Structured Outputs` + Pydantic).

## Architecture & Pipeline Flow

The pipeline separates deterministic rule-based validation from LLM-driven semantic auditing to preserve traceability, predictability, and cost control:

1. **Deterministic Ingestion & Validation (`src/ingestion.py` + `src/schemas.py`):**
   - Reads raw catalog rows (`RawCatalogRow`) from CSV and enforces strict validation rules (`ValidatedCatalogItem`): SKU and currency normalization, positive prices, non-negative stock, and duplicate SKU detection.
   - Exports `valid_catalog.json` and `ingestion_issues.csv` to the output directory.
2. **LLM Integration (`src/normalizer.py`):**
   - Loads environment configuration (`NormalizerConfig`), builds an anti-hallucination prompt, and calls the `google-genai` SDK with `response_schema=CatalogAuditResult`.
   - Enforces input `sku` preservation on every audited item.
3. **Batch Auditing, Metrics & Export (`src/auditor.py`):**
   - Processes items with per-item fault tolerance (if an item fails—e.g., due to a `429` rate limit—the batch continues and logs the failure to `audit_errors.json`).
   - Computes summary metrics (`build_audit_summary`) and exports `audited_catalog.json`, `audit_summary.json`, and `audit_errors.json`.
4. **CLI (`src/main.py`):**
   - Provides flags for custom input/output paths, sample limiting (`--limit`), and deterministic-only execution (`--skip-ai`).

## Project Structure

```text
ecommerce-catalog-ai-auditor/
├── data/
│   ├── input/
│   │   └── sample_catalog.csv
│   └── output/
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── schemas.py
│   ├── ingestion.py
│   ├── normalizer.py
│   └── auditor.py
├── tests/
│   ├── __init__.py
│   ├── test_ingestion.py
│   └── test_auditor_and_normalizer.py
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── README.es.md
```

## Key Engineering Decisions

- **Gemini Developer API `response_schema` Compatibility:** `CatalogAuditResult.extracted_attributes` is modeled as `list[ExtractedAttribute]` (`name` and `value`) instead of `dict[str, str]` to avoid unsupported `additionalProperties` in JSON Schema while keeping flexible, strongly-typed key-value extraction.
- **Partial-Failure Resilience:** Errors are isolated per SKU inside `audit_catalog_items` so partial batches still save completed audits alongside a structured error report.
- **Quota-Free Deterministic Unit Tests:** Unit tests use `MagicMock`, `patch`, and `tmp_path` with `pytest` to verify schema enforcement, SKU preservation, partial failures, metrics, and JSON exports without making live API calls.

## Setup & Configuration

1. Create and activate a virtual environment, then install dependencies:

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
pip install -r requirements.txt
```

2. Create a `.env` file from `.env.example` and set your credentials:

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.6-flash
```

## Usage

Run deterministic validation + AI auditing on a 2-item sample:

```bash
python -m src.main --limit 2
```

Run deterministic validation only (without calling Gemini):

```bash
python -m src.main --skip-ai
```

Run with custom input/output paths:

```bash
python -m src.main --input data/input/sample_catalog.csv --output data/output --limit 5
```

## Tests

Run the full unit test suite:

```bash
pytest
```