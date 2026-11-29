import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import List
from pydantic import ValidationError

from src.schemas import RawCatalogRow, ValidatedCatalogItem


@dataclass
class RowIssue:
    """Representa un problema detectado en una fila del CSV."""

    row_number: int
    sku: str
    errors: List[str]

@dataclass
class IngestionResult:
    """Resultado de leer y validar determinísticamente el catálogo."""

    valid_items: List[ValidatedCatalogItem]
    issues: List[RowIssue]

def load_and_validate_catalog(csv_path: Path) -> IngestionResult:
    """Lee el CSV de entrada y separa ítems válidos de filas con errores."""
    if not csv_path.exists():
        raise FileNotFoundError(f"No se encontró el archivo de catálogo: {csv_path}")

    valid_items: List[ValidatedCatalogItem] = []
    issues: List[RowIssue] = []
    seen_skus: set[str] = set()

    with csv_path.open(mode="r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for idx, row_data in enumerate(reader, start=2):
            raw_row = RawCatalogRow(**row_data)
            sku_label = (raw_row.sku or "SIN_SKU").strip().upper()

            try:
                validated = ValidatedCatalogItem(
                    sku = raw_row.sku,
                    raw_title = raw_row.raw_title,
                    raw_description = raw_row.raw_description,
                    category = raw_row.category,
                    brand = raw_row.brand,
                    price = raw_row.price,
                    currency = raw_row.currency,
                    stock = raw_row.stock,
                )

                if validated.sku in seen_skus:
                    issues.append(
                        RowIssue(
                            row_number = idx,
                            sku = validated.sku,
                            errors = ["SKU duplicado en el catálogo"],
                        )
                    )
                    continue

                seen_skus.add(validated.sku)
                valid_items.append(validated)

            except ValidationError as exc:
                error_messages = [
                    f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']}"
                    for err in exc.errors()
                ]
                issues.append(
                    RowIssue(
                        row_number = idx,
                        sku = sku_label,
                        errors = error_messages,
                    )
                )

    return IngestionResult(valid_items = valid_items, issues = issues)

def export_ingestion_results(result: IngestionResult, output_dir: Path) -> None:
    """Guarda los ítems válidos en JSON y las observaciones/errores en CSV."""
    output_dir.mkdir(parents=True, exist_ok=True)

    valid_json_path = output_dir / "valid_catalog.json"
    valid_payload = [item.model_dump() for item in result.valid_items]
    with valid_json_path.open(mode="w", encoding="utf-8") as json_file:
        json.dump(valid_payload, json_file, indent=2, ensure_ascii=False)

    issues_csv_path = output_dir / "ingestion_issues.csv"
    with issues_csv_path.open(mode="w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["row_number", "sku", "errors"])
        for issue in result.issues:
            writer.writerow([issue.row_number, issue.sku, " | ".join(issue.errors)])


def run_ingestion(input_csv: Path, output_dir: Path) -> IngestionResult:
    """Ejecuta la validación determinista y exporta los resultados intermedios."""
    result = load_and_validate_catalog(input_csv)
    export_ingestion_results(result, output_dir)
    return result

if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent.parent
    summary = run_ingestion(
        input_csv=base_dir / "data" / "input" / "sample_catalog.csv",
        output_dir=base_dir / "data" / "output",
    )
    print(f"Válidos: {len(summary.valid_items)} | Con errores: {len(summary.issues)}")