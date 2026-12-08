# E-Commerce Catalog AI Auditor

*[Read in English](README.md)*

Pipeline de Python para validar determinísticamente un catálogo de repuestos y accesorios de e-commerce y auditarlo semánticamente con Gemini mediante salidas estructuradas (`Structured Outputs` + Pydantic).

## Arquitectura y flujo del pipeline

El proyecto separa la validación determinista de la auditoría con IA para mantener trazabilidad, previsibilidad y control de costos:

1. **Ingesta y validación determinista (`src/ingestion.py` + `src/schemas.py`):**
   - Lee el CSV de entrada (`RawCatalogRow`) y valida reglas estrictas (`ValidatedCatalogItem`): normalización de SKU y moneda, precios positivos, stock no negativo y detección de SKUs duplicados.
   - Exporta `valid_catalog.json` y `ingestion_issues.csv` en el directorio de salida.
2. **Integración con LLM (`src/normalizer.py`):**
   - Carga la configuración desde variables de entorno (`NormalizerConfig`), construye el prompt con reglas anti-alucinación y llama a `google-genai` con `response_schema=CatalogAuditResult`.
   - Preserva siempre el `sku` original del ítem validado.
3. **Auditoría por lotes, métricas y exportación (`src/auditor.py`):**
   - Procesa ítems con tolerancia a fallos individuales (si un ítem falla, por ejemplo por rate limit `429`, el lote continúa y el error se registra en `audit_errors.json`).
   - Calcula métricas (`build_audit_summary`) y exporta `audited_catalog.json`, `audit_summary.json` y `audit_errors.json`.
4. **CLI (`src/main.py`):**
   - Expone flags para personalizar entrada/salida, limitar la cantidad de ítems enviados a Gemini (`--limit`) u omitir la IA (`--skip-ai`).

## Estructura del proyecto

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

## Decisiones técnicas clave

- **Compatibilidad con `response_schema` en Gemini Developer API:** `CatalogAuditResult.extracted_attributes` se modeló como `list[ExtractedAttribute]` (`name` y `value`) en lugar de `dict[str, str]` para evitar `additionalProperties`, manteniendo atributos flexibles sin perder validación tipada.
- **Resiliencia ante fallos parciales y límites de cuota:** los errores por SKU se capturan por ítem en `audit_catalog_items` para no perder los ítems ya auditados ni interrumpir la exportación.
- **Tests deterministas sin consumo de cuota:** las pruebas unitarias utilizan `MagicMock`, `patch` y `tmp_path` con `pytest`.

## Instalación y configuración

1. Crear y activar un entorno virtual e instalar dependencias:

```bash
python -m venv venv
# Windows (PowerShell/Bash):
venv\Scripts\activate
pip install -r requirements.txt
```

2. Crear un archivo `.env` a partir de `.env.example` y completar tus valores:

```env
GEMINI_API_KEY=tu_api_key_aqui
GEMINI_MODEL=gemini-3.6-flash
```

## Uso

Ejecutar validación determinista + auditoría IA sobre una muestra de 2 ítems:

```bash
python -m src.main --limit 2
```

Ejecutar solo la validación determinista sin llamar a Gemini:

```bash
python -m src.main --skip-ai
```

Especificar rutas personalizadas de entrada y salida:

```bash
python -m src.main --input data/input/sample_catalog.csv --output data/output --limit 5
```

## Pruebas

Correr toda la suite de tests unitarios:

```bash
pytest
```