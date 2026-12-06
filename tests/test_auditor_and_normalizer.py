from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest

from src.auditor import audit_catalog_items, build_audit_summary, export_audit_results
from src.normalizer import NormalizerConfig, normalize_and_audit_item
from src.schemas import CatalogAuditResult, ExtractedAttribute, ValidatedCatalogItem


def _sample_item(sku: str = "MOT-BRK-001") -> ValidatedCatalogItem:
    return ValidatedCatalogItem(
        sku=sku,
        raw_title="Front Brake Pads Honda CB190R OEM Replacement",
        raw_description="Organic front brake pads set for Honda CB190R street motorcycle.",
        category="Brake Pads",
        brand="Honda",
        price=38.5,
        currency="USD",
        stock=24,
    )

def _sample_audit_result(
        sku: str = "MOT-BRK-001",
        requires_human_review: bool = False,
        suggested_category: str | None = None,
        confidence_score: float = 0.9,
) -> CatalogAuditResult:
    return CatalogAuditResult(
        sku=sku,
        suggested_title="Front Brake Pads - Honda CB190R",
        suggested_description="Organic front brake pads for Honda CB190R.",
        extracted_attributes=[
            ExtractedAttribute(name="part_type", value="Brake Pads"),
            ExtractedAttribute(name="position", value="Front"),
        ],
        issues_detected=[],
        requires_human_review=requires_human_review,
        confidence_score=confidence_score,
        suggested_category=suggested_category,
        seo_keywords=["brake pads", "honda cb190r"],
    )

def test_normalize_and_audit_item_preserves_input_sku() -> None:
    item = _sample_item(sku="MOT-BRK-001")
    config = NormalizerConfig(api_key="test-key", model="gemini-test", temperature=0.2)

    mock_response = MagicMock()
    mock_response.parsed = _sample_audit_result(sku="SKU-DISTINTO")

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_response

    result = normalize_and_audit_item(item=item, client=mock_client, config=config)

    assert isinstance(result, CatalogAuditResult)
    assert result.sku == "MOT-BRK-001"
    mock_client.models.generate_content.assert_called_once()

def test_normalize_and_audit_item_raises_when_parsed_is_none() -> None:
    item = _sample_item()
    config = NormalizerConfig(api_key="test-key", model="gemini-test")

    mock_response = MagicMock()
    mock_response.parsed = None

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_response

    with pytest.raises(ValueError, match="salida estructurada válida"):
        normalize_and_audit_item(item=item, client=mock_client, config=config)

def test_audit_catalog_items_handles_partial_failures() -> None:
    items = [_sample_item("SKU-OK"), _sample_item("SKU-FAIL")]
    config = NormalizerConfig(api_key="test-key", model="gemini-test")

    ok_result = _sample_audit_result(sku="SKU-OK")

    with (
        patch("src.auditor.genai.Client") as mock_client_cls,
        patch(
            "src.auditor.normalize_and_audit_item",
            side_effect=[ok_result, RuntimeError("429 quota exceeded")],
        ),
    ):
        mock_client_cls.return_value = MagicMock()
        audited, errors = audit_catalog_items(items=items, config=config)

    assert len(audited) == 1
    assert audited[0].sku == "SKU-OK"
    assert len(errors) == 1
    assert errors[0]["sku"] == "SKU-FAIL"
    assert "429 quota exceeded" in errors[0]["error"]


def test_build_audit_summary_and_export_audit_results(tmp_path: Path) -> None:
    audited_items = [
        _sample_audit_result(
            sku="SKU-1",
            requires_human_review=True,
            suggested_category="Disc & Drum Brakes",
            confidence_score=0.8,
        ),
        _sample_audit_result(
            sku="SKU-2",
            requires_human_review=False,
            suggested_category=None,
            confidence_score=1.0,
        ),
    ]
    errors = [{"sku": "SKU-3", "error": "timeout"}]

    summary = build_audit_summary(audited_items=audited_items, errors=errors)
    assert summary["total_audited"] == 2
    assert summary["total_errors"] == 1
    assert summary["requires_human_review_count"] == 1
    assert summary["suggested_category_count"] == 1
    assert summary["average_confidence_score"] == 0.9

    paths = export_audit_results(audited_items=audited_items, errors=errors, output_dir=tmp_path)
    assert paths["audited_catalog"].exists()
    assert paths["audit_summary"].exists()
    assert paths["audit_errors"].exists()

    exported_catalog = json.loads(paths["audited_catalog"].read_text(encoding="utf-8"))
    assert len(exported_catalog) == 2
    assert exported_catalog[0]["sku"] == "SKU-1"