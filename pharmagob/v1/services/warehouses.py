import re
from dataclasses import dataclass
from typing import Dict, Iterable, Iterator, List, Optional, Tuple

from pharmagob.v1.models.warehouse import WarehouseModel
from pharmagob.v1.repository_interfaces.warehouses import WarehouseRepositoryInterface

from ._base import BaseService

ALL_UMUS = "ALL"
"""Valor de `allowed_umus` que da acceso a todas las UMUs reales."""

REAL_UMU_PATTERN = "MC[A-Z]{3}[0-9]{6}"
"""CLUES real del Estado de México: `MC` + 3 letras de institución + 6 dígitos
(`MCIMB######`, `MCSSA######`, `MCSME######`). Sin anclas: Mongo la usa como
`^...$` y el operador `regex` de Atlas Search la aplica completa."""

TEST_UMU_PATTERN = "[0-9]{3}"
"""UMUs ficticias de pruebas (`908`, `911`, `666`, `777`): nunca entran por
`ALL`, sólo por lista explícita (en prod el patrón de Keycloak las rechaza)."""

_REAL_UMU = re.compile(f"^{REAL_UMU_PATTERN}$")
_ALLOWED_VALUE = re.compile(f"^({REAL_UMU_PATTERN}|{TEST_UMU_PATTERN})$")


def is_real_umu(umu_id: object) -> bool:
    return isinstance(umu_id, str) and _REAL_UMU.fullmatch(umu_id) is not None


@dataclass(frozen=True)
class AllowedUmusScope:
    """Qué UMUs puede elegir un usuario multi-UMU, ya normalizado desde el
    claim `allowed_umus` del token."""

    all_real: bool
    explicit: Tuple[str, ...]

    @property
    def is_empty(self) -> bool:
        return not self.all_real and not self.explicit

    def allows(self, umu_id: object) -> bool:
        """Regla única de UMU permitida: está en la lista explícita, o el
        usuario tiene `ALL` y la UMU es real."""
        if not isinstance(umu_id, str):
            return False
        if umu_id in self.explicit:
            return True
        return self.all_real and is_real_umu(umu_id)


def allowed_umus_scope(allowed_umus: Optional[Iterable[object]]) -> AllowedUmusScope:
    """Normaliza el claim `allowed_umus`: `ALL` activa las reales; los demás
    valores entran sólo si tienen forma de UMU real o de prueba (los que no,
    se ignoran); sin duplicados y en el orden del claim. Un claim ausente o
    vacío da un alcance vacío (el servicio HTTP decide el error)."""
    all_real = False
    explicit: List[str] = []
    for value in allowed_umus or []:
        if not isinstance(value, str):
            continue
        value = value.strip()
        if value == ALL_UMUS:
            all_real = True
        elif _ALLOWED_VALUE.fullmatch(value) and value not in explicit:
            explicit.append(value)
    return AllowedUmusScope(all_real=all_real, explicit=tuple(explicit))


class WarehouseService(BaseService[WarehouseModel, WarehouseRepositoryInterface]):
    __model__ = WarehouseModel

    def search_by_umu(
        self,
        search_str: str,
        *,
        page: int,
        limit: int,
        type: Optional[str] = None,
        disable: Optional[bool] = None,
        created_at_gt: Optional[int] = None,
        created_at_lt: Optional[int] = None,
        sort: Optional[Dict[str, int]] = None,
    ) -> Tuple[int, Iterator[WarehouseModel]]:
        count, result = self.repository.search_by_umu(
            search_str,
            page=page,
            limit=limit,
            type=type,
            disable=disable,
            created_at_gt=created_at_gt,
            created_at_lt=created_at_lt,
            sort=sort,
        )
        return count, map(lambda r: WarehouseModel(**r), result)

    def get_allowed_paginated(
        self,
        scope: AllowedUmusScope,
        *,
        page: int,
        limit: int,
        and_conditions: Optional[List[tuple]] = None,
        sort: Optional[List[Tuple[str, int]]] = None,
        projection: Optional[List[str]] = None,
    ) -> Tuple[int, Iterator[WarehouseModel]]:
        """Almacenes que el usuario puede elegir, con los filtros de la query
        en `$and` (acotan, nunca amplían)."""
        count, result = self.repository.get_allowed_paginated(
            all_real=scope.all_real,
            explicit=list(scope.explicit),
            real_umu_pattern=REAL_UMU_PATTERN,
            page=page,
            limit=limit,
            and_conditions=and_conditions,
            sort=sort,
            projection=projection,
        )
        return count, map(lambda r: WarehouseModel(**r), result)

    def search_allowed(
        self,
        search_str: str,
        *,
        scope: AllowedUmusScope,
        page: int,
        limit: int,
        type: Optional[str] = None,
        disabled: Optional[bool] = None,
        created_at_gt: Optional[int] = None,
        created_at_lt: Optional[int] = None,
        sort: Optional[Dict[str, int]] = None,
    ) -> Tuple[int, Iterator[WarehouseModel]]:
        """Búsqueda por clave o nombre dentro de los almacenes permitidos."""
        count, result = self.repository.search_allowed(
            search_str,
            all_real=scope.all_real,
            explicit=list(scope.explicit),
            real_umu_pattern=REAL_UMU_PATTERN,
            page=page,
            limit=limit,
            type=type,
            disabled=disabled,
            created_at_gt=created_at_gt,
            created_at_lt=created_at_lt,
            sort=sort,
        )
        return count, map(lambda r: WarehouseModel(**r), result)
