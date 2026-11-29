from pathlib import Path
from src.ingestion import load_and_validate_catalog
from src.schemas import ValidatedCatalogItem


def test_normalizes_sku_currency_and_parses_numbers() -> None:
    item = ValidatedCatalogItem(
        sku=" mot-brk-001 ",
        raw_title="Pastillas de freno delanteras",
        price="$ 12500,50",
        currency="ars",
        stock="15",
    )
    assert item.sku == "MOT-BRK-001"
    assert item.currency == "ARS"
    assert item.price == 12500.50
    assert item.stock == 15

def test_detects_invalid_price_negative_stock_and_duplicate_sku(tmp_path: Path) -> None:
    csv_file = tmp_path / "catalog.csv"
    csv_file.write_text(
        "sku,raw_title,raw_description,category,brand,price,currency,stock\n"
        "SKU-1,Filtro aceite,Desc,Filtros,Hiflofiltro,1000,ARS,5\n"
        "SKU-2,Cadena transmision,Desc,Transmision,DID,-50,ARS,3\n"
        "SKU-3,Bujia iridio,Desc,Encendido,NGK,800,ARS,-2\n"
        "sku-1,Filtro aceite duplicado,Desc,Filtros,Hiflofiltro,1000,ARS,4\n",
        encoding="utf-8",  
    )

    result = load_and_validate_catalog(csv_file)

    assert len(result.valid_items) == 1
    assert result.valid_items[0].sku == "SKU-1"
    assert len(result.issues) == 3
    assert any("SKU duplicado" in err for issue in result.issues for err in issue.errors)