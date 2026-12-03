from abc import ABC, abstractmethod
from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.database import SessionDep
from src.models import Family, Transaction, User
from src.schemas.statistic_schemas import (
    UserTransactionsDTO,
    FamilyTransactionsDTO,
    FamilyStatsResponse,
    UserStatsResponse, FamilyStatsRequest, UserStatsRequest, FamilyTransactionsRequest, UserTransactionsRequest,
)


class AbstractQuery(ABC):
    @abstractmethod
    async def execute(self, options):
        raise NotImplementedError()


class AbstractStatsQuery(AbstractQuery, ABC):
    def __init__(self):
        self.filters: list = []

    def _build_secondary_filters(self, query_options):
        if query_options.from_date is not None:
            self.filters.append(Transaction.created_at >= query_options.from_date)
        if query_options.to_date is not None:
            self.filters.append(Transaction.created_at <= query_options.to_date)


class UserStatsQuery(AbstractStatsQuery):
    def __init__(self, session: SessionDep):
        self.session = session
        super().__init__()

    async def execute(self, options: UserStatsRequest) -> UserStatsResponse:

        self.filters.append(User.id == options.user_id)
        self._build_secondary_filters(options)

        query = (
            select(User)
            .join(Transaction, User.id == Transaction.user_id)
            .options(selectinload(User.stats))
        )

        query = query.where(*self.filters)

        result = await self.session.execute(query)
        user = result.scalars().one_or_none()

        if user:
            return UserStatsResponse.model_validate(user, from_attributes=True)
        else:
            raise ValueError(f"Пользователь с id {options.user_id} не найден")


class FamilyStatsQuery(AbstractStatsQuery):
    def __init__(self, session: SessionDep):
        self.session = session
        super().__init__()

    async def execute(self, options: FamilyStatsRequest) -> FamilyStatsResponse:

        self.filters.append(Family.id == options.family_id)
        self._build_secondary_filters(options)

        query = (
            select(Family)
            .options(selectinload(Family.stats))
            .options(
                selectinload(Family.users)
                .selectinload(User.stats)
            )
        )

        query = query.where(*self.filters)

        result = await self.session.execute(query)
        family = result.scalars().one_or_none()

        if family:
            return FamilyStatsResponse.model_validate(family, from_attributes=True)
        else:
            raise ValueError(f"Семья с id {options.family_id} не найдена")


class AbstractTransactionsQuery(AbstractStatsQuery, ABC):
    def __init__(self):
        super().__init__()

    def _build_secondary_filters(self, query_options):
        super()._build_secondary_filters(query_options)
        if query_options.categories is not None:
            self.filters.append(Transaction.category.in_(query_options.categories))


class FamilyTransactionsQuery(AbstractTransactionsQuery):
    def __init__(self, session: SessionDep):
        self.session = session
        super().__init__()

    async def execute(self, options: FamilyTransactionsRequest) -> FamilyTransactionsDTO:

        self.filters.append(Family.id == options.family_id)
        self._build_secondary_filters(options)

        query = (
            select(Family)
            .outerjoin(User, Family.id == User.family_id)
            .outerjoin(Transaction, User.id == Transaction.user_id)
            .options(
                selectinload(Family.users)
                .selectinload(User.transactions))
        )

        query = query.where(*self.filters)

        result = await self.session.execute(query)
        family = result.scalars().one_or_none()

        if family:
            return FamilyTransactionsDTO.model_validate(family, from_attributes=True)
        else:
            raise ValueError(f"Семья с id {options.family_id} не найдена")


class UserTransactionsQuery(AbstractTransactionsQuery):
    def __init__(self, session: SessionDep):
        self.session = session
        super().__init__()

    async def execute(self, options: UserTransactionsRequest) -> UserTransactionsDTO:
        self.filters.append(User.id == options.user_id)
        self._build_secondary_filters(options)

        query = (
            select(User)
            .outerjoin(Transaction, User.id == Transaction.user_id)
            .options(selectinload(User.transactions))
            .where(*self.filters)
        )

        result = await self.session.execute(query)
        user = result.scalars().one_or_none()

        if user:
            return UserTransactionsDTO.model_validate(user, from_attributes=True)
        else:
            raise ValueError(f"Пользователь с id {options.user_id} не найден")

UserStatsQueryDep = Annotated[UserStatsQuery, Depends(UserStatsQuery)]
FamilyStatsQueryDep = Annotated[FamilyStatsQuery, Depends(FamilyStatsQuery)]
UserTransactionsQueryDep = Annotated[UserTransactionsQuery, Depends(UserTransactionsQuery)]
FamilyTransactionsQueryDep = Annotated[FamilyTransactionsQuery, Depends(FamilyTransactionsQuery)]
