from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.schemas import CatalogAuditResult, ValidatedCatalogItem


@dataclass(frozen=True)
class NormalizerConfig:
    api_key: str
    model: str
    temperature: float = 0.2


def load_normalizer_config() -> NormalizerConfig:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip()

    if not api_key:
        raise ValueError("Falta GEMINI_API_KEY en el entorno o en el archivo .env")
    if not model:
        raise ValueError("Falta GEMINI_MODEL en el entorno o en el archivo .env")

    return NormalizerConfig(api_key=api_key, model=model)


def build_normalization_prompt(item: ValidatedCatalogItem) -> str:
    return (
        "Audita y enriquece semánticamente el siguiente ítem ya validado de un catálogo "
        "de repuestos y accesorios para e-commerce.\n"
        "Reglas estrictas:\n"
        "1. No inventes especificaciones técnicas, medidas, modelos ni compatibilidades que no "
        "estén respaldadas por los datos del ítem.\n"
        "2. Si faltan datos relevantes (como posición, compatibilidad o detalles técnicos) o "
        "hay inconsistencias entre título, descripción, marca y categoría, anótalos en "
        "`issues_detected` y evalúa poner `requires_human_review = True`.\n"
        "3. Completa `suggested_category` solo si la categoría actual resulta incorrecta o "
        "demasiado imprecisa; si es adecuada, usa `null`.\n"
        "4. Mantén `sku` exactamente igual al del ítem de entrada.\n\n"
        f"Datos del ítem:\n"
        f"- sku: {item.sku}\n"
        f"- raw_title: {item.raw_title}\n"
        f"- raw_description: {item.raw_description}\n"
        f"- category: {item.category}\n"
        f"- brand: {item.brand}\n"
        f"- price: {item.price} {item.currency}\n"
        f"- stock: {item.stock}\n"
    )


def normalize_and_audit_item(
    item: ValidatedCatalogItem,
    client: genai.Client,
    config: NormalizerConfig,
) -> CatalogAuditResult:
    response = client.models.generate_content(
        model=config.model,
        contents=build_normalization_prompt(item),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=CatalogAuditResult,
            temperature=config.temperature,
        ),
    )

    if response.parsed is None:
        raise ValueError(f"Gemini no devolvió una salida estructurada válida para el SKU {item.sku}")

    if isinstance(response.parsed, CatalogAuditResult):
        result = response.parsed
    else:
        result = CatalogAuditResult.model_validate(response.parsed)

    return result.model_copy(update={"sku": item.sku})