"""Broker management endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status

from app.api.deps import BrokerServiceDep
from app.schemas.broker import (
    BrokerConnectionResult,
    BrokerCreate,
    BrokerRead,
    BrokerUpdate,
)
from app.services.broker_service import BrokerNotFoundError

router = APIRouter(prefix="/brokers", tags=["brokers"])


@router.get("", response_model=list[BrokerRead])
async def list_brokers(service: BrokerServiceDep) -> list[BrokerRead]:
    brokers = await service.list_brokers()
    return [BrokerRead.model_validate(b) for b in brokers]


@router.post("", response_model=BrokerRead, status_code=status.HTTP_201_CREATED)
async def create_broker(payload: BrokerCreate, service: BrokerServiceDep) -> BrokerRead:
    broker = await service.create_broker(payload)
    return BrokerRead.model_validate(broker)


@router.get("/{broker_id}", response_model=BrokerRead)
async def get_broker(broker_id: uuid.UUID, service: BrokerServiceDep) -> BrokerRead:
    try:
        broker = await service.get_broker(broker_id)
    except BrokerNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Broker not found")
    return BrokerRead.model_validate(broker)


@router.patch("/{broker_id}", response_model=BrokerRead)
async def update_broker(
    broker_id: uuid.UUID, payload: BrokerUpdate, service: BrokerServiceDep
) -> BrokerRead:
    try:
        broker = await service.update_broker(broker_id, payload)
    except BrokerNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Broker not found")
    return BrokerRead.model_validate(broker)


@router.delete("/{broker_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_broker(broker_id: uuid.UUID, service: BrokerServiceDep) -> None:
    try:
        await service.delete_broker(broker_id)
    except BrokerNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Broker not found")


@router.post("/{broker_id}/test-connection", response_model=BrokerConnectionResult)
async def test_connection(
    broker_id: uuid.UUID, service: BrokerServiceDep
) -> BrokerConnectionResult:
    try:
        return await service.test_connection(broker_id)
    except BrokerNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Broker not found")
