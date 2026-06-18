"""Strategy business logic with cross-entity validation."""
from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.broker_pair import BrokerPair
from app.models.enums import ExitMethod
from app.models.strategy import Strategy
from app.models.symbol_mapping import SymbolMapping
from app.repositories.strategy_repository import StrategyRepository
from app.schemas.strategy import StrategyCreate, StrategyUpdate
from app.services.exceptions import DomainValidationError, EntityNotFoundError


class StrategyService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = StrategyRepository(session)

    async def list_strategies(self) -> Sequence[Strategy]:
        return await self.repo.list()

    async def get_strategy(self, strategy_id: uuid.UUID) -> Strategy:
        strategy = await self.repo.get(strategy_id)
        if strategy is None:
            raise EntityNotFoundError("Strategy", strategy_id)
        return strategy

    async def _validate_mapping_belongs_to_pair(
        self, broker_pair_id: uuid.UUID, symbol_mapping_id: uuid.UUID
    ) -> None:
        pair = await self.session.get(BrokerPair, broker_pair_id)
        if pair is None:
            raise EntityNotFoundError("BrokerPair", broker_pair_id)
        mapping = await self.session.get(SymbolMapping, symbol_mapping_id)
        if mapping is None:
            raise EntityNotFoundError("SymbolMapping", symbol_mapping_id)
        if mapping.broker_pair_id != broker_pair_id:
            raise DomainValidationError(
                "symbol_mapping does not belong to the selected broker_pair"
            )

    @staticmethod
    def _validate_exit(exit_method: ExitMethod, exit_offset_seconds: int | None) -> None:
        if exit_method == ExitMethod.TIME_BASED and exit_offset_seconds is None:
            raise DomainValidationError(
                "exit_offset_seconds is required when exit_method is 'time_based'"
            )
        if exit_method == ExitMethod.MANUAL and exit_offset_seconds is not None:
            raise DomainValidationError(
                "exit_offset_seconds must be empty when exit_method is 'manual'"
            )

    async def create_strategy(self, data: StrategyCreate) -> Strategy:
        await self._validate_mapping_belongs_to_pair(
            data.broker_pair_id, data.symbol_mapping_id
        )
        self._validate_exit(data.exit_method, data.exit_offset_seconds)
        strategy = Strategy(
            name=data.name,
            broker_pair_id=data.broker_pair_id,
            symbol_mapping_id=data.symbol_mapping_id,
            direction=data.direction,
            entry_offset_seconds=data.entry_offset_seconds,
            exit_method=data.exit_method,
            exit_offset_seconds=data.exit_offset_seconds,
            is_enabled=data.is_enabled,
        )
        return await self.repo.add(strategy)

    async def update_strategy(
        self, strategy_id: uuid.UUID, data: StrategyUpdate
    ) -> Strategy:
        strategy = await self.get_strategy(strategy_id)

        new_mapping_id = (
            data.symbol_mapping_id
            if data.symbol_mapping_id is not None
            else strategy.symbol_mapping_id
        )
        if data.symbol_mapping_id is not None:
            await self._validate_mapping_belongs_to_pair(
                strategy.broker_pair_id, new_mapping_id
            )

        new_exit_method = (
            data.exit_method if data.exit_method is not None else strategy.exit_method
        )
        new_exit_offset = (
            data.exit_offset_seconds
            if "exit_offset_seconds" in data.model_fields_set
            else strategy.exit_offset_seconds
        )
        self._validate_exit(new_exit_method, new_exit_offset)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(strategy, field, value)
        await self.session.flush()
        return await self.get_strategy(strategy.id)

    async def delete_strategy(self, strategy_id: uuid.UUID) -> None:
        strategy = await self.get_strategy(strategy_id)
        await self.repo.delete(strategy)
