"""Symbol mapping endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status

from app.api.deps import SymbolMappingServiceDep
from app.schemas.symbol_mapping import (
    SymbolMappingCreate,
    SymbolMappingRead,
    SymbolMappingUpdate,
)

router = APIRouter(prefix="/symbol-mappings", tags=["symbol-mappings"])


@router.get("", response_model=list[SymbolMappingRead])
async def list_symbol_mappings(
    service: SymbolMappingServiceDep,
    broker_pair_id: uuid.UUID | None = Query(default=None),
) -> list[SymbolMappingRead]:
    items = await service.list_mappings(broker_pair_id=broker_pair_id)
    return [SymbolMappingRead.model_validate(m) for m in items]


@router.post("", response_model=SymbolMappingRead, status_code=status.HTTP_201_CREATED)
async def create_symbol_mapping(
    payload: SymbolMappingCreate, service: SymbolMappingServiceDep
) -> SymbolMappingRead:
    return SymbolMappingRead.model_validate(await service.create_mapping(payload))


@router.get("/{mapping_id}", response_model=SymbolMappingRead)
async def get_symbol_mapping(
    mapping_id: uuid.UUID, service: SymbolMappingServiceDep
) -> SymbolMappingRead:
    return SymbolMappingRead.model_validate(await service.get_mapping(mapping_id))


@router.patch("/{mapping_id}", response_model=SymbolMappingRead)
async def update_symbol_mapping(
    mapping_id: uuid.UUID,
    payload: SymbolMappingUpdate,
    service: SymbolMappingServiceDep,
) -> SymbolMappingRead:
    return SymbolMappingRead.model_validate(
        await service.update_mapping(mapping_id, payload)
    )


@router.delete("/{mapping_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_symbol_mapping(
    mapping_id: uuid.UUID, service: SymbolMappingServiceDep
) -> None:
    await service.delete_mapping(mapping_id)
