"""Strategy endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, status

from app.api.deps import StrategyServiceDep
from app.schemas.strategy import StrategyCreate, StrategyRead, StrategyUpdate

router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.get("", response_model=list[StrategyRead])
async def list_strategies(service: StrategyServiceDep) -> list[StrategyRead]:
    items = await service.list_strategies()
    return [StrategyRead.model_validate(s) for s in items]


@router.post("", response_model=StrategyRead, status_code=status.HTTP_201_CREATED)
async def create_strategy(
    payload: StrategyCreate, service: StrategyServiceDep
) -> StrategyRead:
    return StrategyRead.model_validate(await service.create_strategy(payload))


@router.get("/{strategy_id}", response_model=StrategyRead)
async def get_strategy(
    strategy_id: uuid.UUID, service: StrategyServiceDep
) -> StrategyRead:
    return StrategyRead.model_validate(await service.get_strategy(strategy_id))


@router.patch("/{strategy_id}", response_model=StrategyRead)
async def update_strategy(
    strategy_id: uuid.UUID, payload: StrategyUpdate, service: StrategyServiceDep
) -> StrategyRead:
    return StrategyRead.model_validate(
        await service.update_strategy(strategy_id, payload)
    )


@router.delete("/{strategy_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_strategy(
    strategy_id: uuid.UUID, service: StrategyServiceDep
) -> None:
    await service.delete_strategy(strategy_id)
