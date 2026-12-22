"""DOM-14: UMUs permitidas de un usuario multi-UMU (claim `allowed_umus`)."""

from unittest.mock import MagicMock

import pytest

from pharmagob.v1.models.warehouse import WarehouseModel
from pharmagob.v1.services.warehouses import (
    REAL_UMU_PATTERN,
    AllowedUmusScope,
    WarehouseService,
    allowed_umus_scope,
    is_real_umu,
)


@pytest.mark.parametrize(
    "claim,all_real,explicit",
    [
        (["MCIMB007926", "MCSSA001006"], False, ("MCIMB007926", "MCSSA001006")),
        (["ALL"], True, ()),
        (["ALL", "908"], True, ("908",)),
        (["ALL", "basura", "MCIMB000001"], True, ("MCIMB000001",)),
        (["908", "908", " MCIMB000001 "], False, ("908", "MCIMB000001")),
        (["all", "mcimb000001", "MCIMB00001", "MCIMB0000011", 908, None], False, ()),
        ([], False, ()),
        (None, False, ()),
    ],
)
def test_scope_normalizes_the_claim(claim, all_real, explicit):
    scope = allowed_umus_scope(claim)
    assert scope == AllowedUmusScope(all_real=all_real, explicit=explicit)
    assert scope.is_empty is (not all_real and not explicit)


@pytest.mark.parametrize(
    "umu_id,real",
    [
        ("MCIMB007926", True),
        ("MCSSA001006", True),
        ("MCSME000011", True),
        ("908", False),
        ("ALL", False),
        ("DFIMB007926", False),
        ("MCIMB07926", False),
        ("mcimb007926", False),
        (None, False),
    ],
)
def test_is_real_umu(umu_id, real):
    assert is_real_umu(umu_id) is real


def test_all_allows_only_real_umus_plus_the_explicit_ones():
    scope = allowed_umus_scope(["ALL", "908"])
    assert scope.allows("MCIMB007926")
    assert scope.allows("MCSSA001006")
    assert scope.allows("908")
    assert not scope.allows("911")
    assert not scope.allows("ALL")
    assert not scope.allows(None)


def test_explicit_list_allows_nothing_else():
    scope = allowed_umus_scope(["MCIMB007926"])
    assert scope.allows("MCIMB007926")
    assert not scope.allows("MCSSA001006")
    assert allowed_umus_scope([]).allows("MCIMB007926") is False


def warehouse_doc(umu_id: str) -> dict:
    return WarehouseModel(
        _id=umu_id,
        umu_id=umu_id,
        name=f"Farmacia {umu_id}",
        type="PHARMA",
        code=umu_id,
        description=None,
        address=None,
    ).dict()


def test_service_lists_allowed_with_the_scope_and_maps_models():
    repo = MagicMock()
    repo.get_allowed_paginated.return_value = (1, iter([warehouse_doc("MCIMB007926")]))
    srv = WarehouseService(repo)
    count, items = srv.get_allowed_paginated(
        allowed_umus_scope(["ALL", "908"]),
        page=2,
        limit=50,
        and_conditions=[("type", "=", "PHARMA")],
        sort=[("umu_id", 1)],
    )
    items = list(items)
    assert count == 1
    assert isinstance(items[0], WarehouseModel) and items[0].umu_id == "MCIMB007926"
    repo.get_allowed_paginated.assert_called_once_with(
        all_real=True,
        explicit=["908"],
        real_umu_pattern=REAL_UMU_PATTERN,
        page=2,
        limit=50,
        and_conditions=[("type", "=", "PHARMA")],
        sort=[("umu_id", 1)],
        projection=None,
    )


def test_service_searches_allowed_with_the_scope_and_maps_models():
    repo = MagicMock()
    repo.search_allowed.return_value = (2, [warehouse_doc("MCSSA001006")])
    srv = WarehouseService(repo)
    count, items = srv.search_allowed(
        "Vale",
        scope=allowed_umus_scope(["MCSSA001006", "MCIMB007926"]),
        page=1,
        limit=20,
        type="SUBPHARMA",
        disabled=False,
    )
    assert count == 2
    assert [w.umu_id for w in items] == ["MCSSA001006"]
    repo.search_allowed.assert_called_once_with(
        "Vale",
        all_real=False,
        explicit=["MCSSA001006", "MCIMB007926"],
        real_umu_pattern=REAL_UMU_PATTERN,
        page=1,
        limit=20,
        type="SUBPHARMA",
        disabled=False,
        created_at_gt=None,
        created_at_lt=None,
        sort=None,
    )
