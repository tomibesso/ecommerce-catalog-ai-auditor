from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

class RawCatalogRow(BaseModel):
    """Fila tal como llega del CSV antes de aplicar validaciones estrictas."""

    model_config = ConfigDict(str_strip_whitespace=True)

    sku: Optional[str] = None
    raw_title: Optional[str] = None
    raw_description: Optional[str] = None
    category: Optional[str] = None
    brand: Optional[str] = None
    price: Optional[str] = None
    currency: Optional[str] = None
    stock: Optional[str] = None

class ValidatedCatalogItem(BaseModel):
    """Ítem que cumple las reglas determininstas mínimas para entrar al catálogo."""

    model_config = ConfigDict(str_strip_whitespace=True)

    sku: str = Field(..., min_length=2)
    raw_title: str = Field(..., min_length=3)
    raw_description: Optional[str] = None
    category: Optional[str] = None
    brand: Optional[str] = None
    price: float = Field(..., gt=0)
    currency: str = Field(..., min_length=3, max_length=3)
    stock: int = Field(..., ge=0)

    @field_validator("sku", mode="before")
    @classmethod
    def normalize_sku(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("price", mode="before")
    @classmethod
    def normalize_price(cls, value: object) -> object:
        if value is None or value == "":
            raise ValueError("Precio faltante")
        if isinstance(value, str):
            cleaned = value.strip().replace("$", "").replace(",", ".")
            return float(cleaned)
        return value

    @field_validator("stock", mode="before")
    @classmethod
    def parse_stock(cls, value: object) -> object:
        if value is None or value == "":
            raise ValueError("Stock faltante")
        if isinstance(value, str):
            return int(float(value.strip()))
        return value


class ExtractedAttribute(BaseModel):
    name: str = Field(..., min_length=1, description="Nombre del atributo extraído (ej. part_type, position, compatibility, material)")
    value: str = Field(..., min_length=1, description="Valor del atributo extraído del texto crudo")

class CatalogAuditResult(BaseModel):
    sku: str = Field(..., min_length=1, description="SKU normalizado del ítem auditado")
    suggested_title: str = Field(..., min_length=1, description="Título limpio y estandarizado para e-commerce")
    suggested_description: str = Field(
        ...,
        min_length=1,
        description="Descripción breve y clara basada únicamente en datos reales del ítem",
    )
    extracted_attributes: list[ExtractedAttribute] = Field(
        default_factory=list,
        description="Lista de atributos clave extraídos del texto crudo sin inventar datos.",
    )
    issues_detected: list[str] = Field(
        default_factory=list,
        description="Observaciones o inconsistencias detectadas en el ítem",
    )
    requires_human_review: bool = Field(
        default=False,
        description="Indica si conviene revisión manual antes de publicar"
    )
    confidence_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Nivel de confianza de la auditoria entre 0.0 y 1.0",
    )
    suggested_category: str | None = Field(
        default=None,
        description="Categoría sugerida si la actual resulta incorrecta o imprecisa",
    )
    seo_keywords: list[str] = Field(
        default_factory=list,
        description="Palabras clave relevantes para SEO y búsqueda interna",
    )