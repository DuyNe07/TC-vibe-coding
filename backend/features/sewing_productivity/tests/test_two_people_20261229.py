"""Fix 2026-12-29: the whole catalog is saved at once, so an old screen must not bring old rows back."""

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import StaleDataError
from backend.features.sewing_productivity.dto.catalog_dto import ProductGroupRowDTO, SaveProductGroupsRequest
from backend.features.sewing_productivity.services.get_catalogs_service import GetCatalogsService
from backend.features.sewing_productivity.services.save_product_groups_service import SaveProductGroupsService


def test_a_catalog_saved_meanwhile_is_not_replaced() -> None:
    seen = GetCatalogsService().handle(EmptyRequest())
    assert set(seen.data_stamps) == {"products", "customers", "lines", "styles"}
    stamp = seen.data_stamps["products"]
    added = [*seen.product_groups, ProductGroupRowDTO(product_name="VITRIOL", product_group="Khác")]
    SaveProductGroupsService().handle(SaveProductGroupsRequest(rows=added, data_stamp=stamp))
    with pytest.raises(StaleDataError):
        SaveProductGroupsService().handle(SaveProductGroupsRequest(rows=seen.product_groups, data_stamp=stamp))
    now = GetCatalogsService().handle(EmptyRequest())
    assert "VITRIOL" in {row.product_name for row in now.product_groups}
    SaveProductGroupsService().handle(
        SaveProductGroupsRequest(rows=seen.product_groups, data_stamp=now.data_stamps["products"])
    )
