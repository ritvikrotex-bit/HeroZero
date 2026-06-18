"""Broker business logic: orchestrates repository + MT5 client, handles secrets."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import encrypt_secret
from app.models.broker import Broker, BrokerStatus
from app.repositories.broker_repository import BrokerRepository
from app.schemas.broker import (
    BrokerConnectionResult,
    BrokerCreate,
    BrokerUpdate,
)
from app.services.mt5.base import MT5Credentials, MT5ExecutionClient


class BrokerNotFoundError(Exception):
    def __init__(self, broker_id: uuid.UUID):
        super().__init__(f"Broker {broker_id} not found")
        self.broker_id = broker_id


class BrokerService:
    def __init__(self, session: AsyncSession, mt5_client: MT5ExecutionClient):
        self.session = session
        self.repo = BrokerRepository(session)
        self.mt5 = mt5_client

    async def list_brokers(self) -> Sequence[Broker]:
        return await self.repo.list()

    async def get_broker(self, broker_id: uuid.UUID) -> Broker:
        broker = await self.repo.get(broker_id)
        if broker is None:
            raise BrokerNotFoundError(broker_id)
        return broker

    async def create_broker(self, data: BrokerCreate) -> Broker:
        broker = Broker(
            name=data.name,
            mt5_login=data.mt5_login,
            password_encrypted=encrypt_secret(data.password),
            server=data.server,
            leverage=data.leverage,
            server_utc_offset_minutes=data.server_utc_offset_minutes,
            status=BrokerStatus.INACTIVE,
        )
        return await self.repo.add(broker)

    async def update_broker(self, broker_id: uuid.UUID, data: BrokerUpdate) -> Broker:
        broker = await self.get_broker(broker_id)
        if data.name is not None:
            broker.name = data.name
        if data.mt5_login is not None:
            broker.mt5_login = data.mt5_login
        if data.password is not None:
            broker.password_encrypted = encrypt_secret(data.password)
        if data.server is not None:
            broker.server = data.server
        if data.leverage is not None:
            broker.leverage = data.leverage
        if data.server_utc_offset_minutes is not None:
            broker.server_utc_offset_minutes = data.server_utc_offset_minutes
        if data.status is not None:
            broker.status = data.status
        await self.session.flush()
        await self.session.refresh(broker)
        return broker

    async def delete_broker(self, broker_id: uuid.UUID) -> None:
        broker = await self.get_broker(broker_id)
        await self.repo.delete(broker)

    async def test_connection(self, broker_id: uuid.UUID) -> BrokerConnectionResult:
        """Run a (mock) MT5 connection test and persist the resulting status."""
        broker = await self.get_broker(broker_id)
        creds = self._credentials(broker)

        result = await self.mt5.test_connection(creds)
        new_status = BrokerStatus.ACTIVE if result.connected else BrokerStatus.ERROR

        balance = equity = free_margin = None
        if result.connected:
            info = await self.mt5.account_info(creds)
            balance, equity, free_margin = info.balance, info.equity, info.free_margin

        await self.repo.set_status(broker, new_status)

        return BrokerConnectionResult(
            broker_id=broker.id,
            connected=result.connected,
            status=new_status,
            message=result.message,
            server_time=result.server_time,
            balance=balance,
            equity=equity,
            free_margin=free_margin,
            latency_ms=result.latency_ms,
        )

    def _credentials(self, broker: Broker) -> MT5Credentials:
        from app.core.security import decrypt_secret

        return MT5Credentials(
            login=broker.mt5_login,
            password=decrypt_secret(broker.password_encrypted),
            server=broker.server,
            leverage=broker.leverage,
        )
