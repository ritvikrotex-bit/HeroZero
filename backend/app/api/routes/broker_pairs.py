"""Broker pair endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, status

from app.api.deps import BrokerPairServiceDep
from app.schemas.broker_pair import (
    BrokerPairCreate,
    BrokerPairRead,
    BrokerPairUpdate,
)

router = APIRouter(prefix="/broker-pairs", tags=["broker-pairs"])


@router.get("", response_model=list[BrokerPairRead])
async def list_broker_pairs(service: BrokerPairServiceDep) -> list[BrokerPairRead]:
    pairs = await service.list_pairs()
    return [BrokerPairRead.model_validate(p) for p in pairs]


@router.post("", response_model=BrokerPairRead, status_code=status.HTTP_201_CREATED)
async def create_broker_pair(
    payload: BrokerPairCreate, service: BrokerPairServiceDep
) -> BrokerPairRead:
    return BrokerPairRead.model_validate(await service.create_pair(payload))


@router.get("/{pair_id}", response_model=BrokerPairRead)
async def get_broker_pair(
    pair_id: uuid.UUID, service: BrokerPairServiceDep
) -> BrokerPairRead:
    return BrokerPairRead.model_validate(await service.get_pair(pair_id))


@router.patch("/{pair_id}", response_model=BrokerPairRead)
async def update_broker_pair(
    pair_id: uuid.UUID, payload: BrokerPairUpdate, service: BrokerPairServiceDep
) -> BrokerPairRead:
    return BrokerPairRead.model_validate(await service.update_pair(pair_id, payload))


@router.delete("/{pair_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_broker_pair(
    pair_id: uuid.UUID, service: BrokerPairServiceDep
) -> None:
    await service.delete_pair(pair_id)
