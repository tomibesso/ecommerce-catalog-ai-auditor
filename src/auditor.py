from __future__ import annotations

import json
import logging
from pathlib import Path
from google import genai

from src.normalizer import NormalizerConfig, load_normalizer_config, normalize_and_audit_item
from src.schemas import CatalogAuditResult, ValidatedCatalogItem

logger = logging.getLogger(__name__)


def audit_catalog_items(
    items: list[ValidatedCatalogItem],
    config: NormalizerConfig | None = None,
) -> tuple[list[CatalogAuditResult], list[dict[str, str]]]:
    cfg = config or load_normalizer_config()
    client = genai.Client(api_key=cfg.api_key)

    audited: list[CatalogAuditResult] = []
    errors: list[dict[str, str]] = []

    for item in items:
        try:
            result = normalize_and_audit_item(item=item, client=client, config=cfg)
            audited.append(result)
        except Exception as exc:
            logger.warning("Error auditando SKU %s: %s", item.sku, exc)
            errors.append({"sku": item.sku, "error": str(exc)})

    return audited, errors


def build_audit_summary(
    audited_items: list[CatalogAuditResult],
    errors: list[dict[str, str]],
) -> dict[str, object]:
    total_audited = len(audited_items)
    review_count = sum(1 for item in audited_items if item.requires_human_review)
    category_suggestions = sum(1 for item in audited_items if item.suggested_category is not None)
    avg_confidence = (
        round(sum(item.confidence_score for item in audited_items) / total_audited, 3)
        if total_audited > 0
        else 0.0
    )

    return {
        "total_audited": total_audited,
        "total_errors": len(errors),
        "requires_human_review_count": review_count,
        "suggested_category_count": category_suggestions,
        "average_confidence_score": avg_confidence,
    }


def export_audit_results(
    audited_items: list[CatalogAuditResult],
    errors: list[dict[str, str]],
    output_dir: Path,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    audited_path = output_dir / "audited_catalog.json"
    summary_path = output_dir / "audit_summary.json"
    errors_path = output_dir / "audit_errors.json"

    audited_payload = [item.model_dump(mode="json") for item in audited_items]
    summary_payload = build_audit_summary(audited_items=audited_items, errors=errors)

    audited_path.write_text(json.dumps(audited_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    summary_path.write_text(json.dumps(summary_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    errors_path.write_text(json.dumps(errors, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "audited_catalog": audited_path,
        "audit_summary": summary_path,
        "audit_errors": errors_path,
    }