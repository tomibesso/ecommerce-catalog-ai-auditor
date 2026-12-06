from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.auditor import audit_catalog_items, build_audit_summary, export_audit_results
from src.ingestion import run_ingestion

logger = logging.getLogger(__name__)

def get_project_root() -> Path:
    return Path(__file__).resolve().parent.parent

def parse_args() -> argparse.Namespace:
    root = get_project_root()
    parser = argparse.ArgumentParser(
        description="Pipeline de validación determinista y auditoría semántica con IA para catálogo e-commerce."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=root / "data" / "input" / "sample_catalog.csv",
        help="Ruta al archivo CSV de entrada (por defecto: data/input/sample.catalog.csv).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=root / "data" / "output",
        help="Carpeta de salida para los archivos generados (por defecto: data/output).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Cantidad máxima de ítems válidos a auditar con IA (útil para pruebas de muestreo).",
    )
    parser.add_argument(
        "--skip-ai",
        action="store_true",
        help="Ejecuta solo la ingesta y validación determinista sin llamar a Gemini.",
    )
    return parser.parse_args()

def run_pipeline(
        input_csv: Path,
        output_dir: Path,
        limit: int | None = None,
        skip_ai: bool = False,
) -> None:
    ingestion_result = run_ingestion(input_csv=input_csv, output_dir=output_dir)
    print(
        f"[Ingesta] Válidos: {len(ingestion_result.valid_items)} | "
        f"Con errores/duplicados: {len(ingestion_result.issues)}"
    )

    if skip_ai:
        print("[Auditoría IA] Omitida por bandera --skip-ai.")
        return

    items_to_audit = ingestion_result.valid_items
    if limit is not None:
        if limit < 0:
            raise ValueError("--limit no puede ser un número negativo.")
        items_to_audit = items_to_audit[:limit]

    print(f"[Auditoría IA] Auditando {len(items_to_audit)} ítem(s) válido(s)...")
    audited_items, errors = audit_catalog_items(items=items_to_audit)
    exported_paths = export_audit_results(
        audited_items=audited_items,
        errors=errors,
        output_dir=output_dir,
    )
    summary = build_audit_summary(audited_items=audited_items, errors=errors)

    print(
        f"[Auditoría IA] Completada -> Auditados: {summary['total_audited']} | "
        f"Revisión humana: {summary['requires_human_review_count']} | "
        f"Categoría sugerida: {summary['suggested_category_count']} | "
        f"Errores: {summary['total_errors']}"
    )
    for label, path in exported_paths.items():
        print(f"  - {label}: {path}")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    args = parse_args()
    run_pipeline(
        input_csv=args.input,
        output_dir=args.output,
        limit=args.limit,
        skip_ai=args.skip_ai,
    )


if __name__ == "__main__":
    main()