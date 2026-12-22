from abc import abstractmethod
from typing import Dict, Iterator, List, Optional, Tuple

from ._base import BaseRepositoryInterface


class WarehouseRepositoryInterface(BaseRepositoryInterface):
    @abstractmethod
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
    ) -> Tuple[int, List[dict]]:
        raise NotImplementedError

    @abstractmethod
    def get_allowed_paginated(
        self,
        *,
        all_real: bool,
        explicit: List[str],
        real_umu_pattern: str,
        page: int,
        limit: int,
        and_conditions: Optional[List[tuple]] = None,
        sort: Optional[List[Tuple[str, int]]] = None,
        projection: Optional[List[str]] = None,
    ) -> Tuple[int, Iterator[dict]]:
        """Almacenes que el usuario puede elegir (multi-UMU, DOM-14).

        `all_real`: incluir toda UMU cuyo `umu_id` cumpla `real_umu_pattern`
        (ancladas por el repositorio) y no esté deshabilitada.
        `explicit`: UMUs asignadas una por una, se incluyan o no en las reales.
        Sin `all_real` y sin `explicit` no debe consultar: devuelve `(0, [])`.
        """
        raise NotImplementedError

    @abstractmethod
    def search_allowed(
        self,
        search_str: str,
        *,
        all_real: bool,
        explicit: List[str],
        real_umu_pattern: str,
        page: int,
        limit: int,
        type: Optional[str] = None,
        disabled: Optional[bool] = None,
        created_at_gt: Optional[int] = None,
        created_at_lt: Optional[int] = None,
        sort: Optional[Dict[str, int]] = None,
    ) -> Tuple[int, List[dict]]:
        """Búsqueda por clave o nombre dentro de los almacenes permitidos."""
        raise NotImplementedError
