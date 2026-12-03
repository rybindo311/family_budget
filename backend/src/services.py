from abc import ABC, abstractmethod
from typing import Annotated

from fastapi import Depends

from src.repositories.queries import (
    FamilyTransactionsQueryDep,
    UserTransactionsQueryDep, UserStatsQueryDep, FamilyStatsQueryDep,
)
from src.repositories.repositories import FamilyRepoDep, TransactionRepoDep, UserRepoDep
from src.schemas.base import *
from src.schemas.statistic_schemas import (
    UserStatsResponse, FamilyStatsResponse, UserTransactionsDTO, UserTransactionsResponse,
    CategoryTransactionsResponse, FamilyTransactionsDTO, FamilyTransactionsResponse,
    UserStatsRequest, FamilyStatsRequest,
)


class CRUDService(ABC):
    @abstractmethod
    async def get(self, id: int):
        raise NotImplementedError

    @abstractmethod
    async def get_all(self, schema: CreateSchemaType):
        raise NotImplementedError

    @abstractmethod
    async def create(self, data: CreateSchemaType):
        raise NotImplementedError

    @abstractmethod
    async def update(self, id: int, data: UpdateSchemaType):
        raise NotImplementedError

    @abstractmethod
    async def delete(self, id: int):
        raise NotImplementedError


class UserService:
    def __init__(self, repo: UserRepoDep):
        self.repo = repo

    async def get_by_id(self, id: int) -> ResponseUserSchema:
        user = await self.repo.get(id)
        if not user:
            raise ValueError("Пользователь не найден")
        return user

    async def get_all(self, skip: int = 0, limit: int = 20) -> list[ResponseUserSchema]:
        return await self.repo.get_all()

    async def get_by_email(self, email: str) -> ResponseUserSchema:
        result = await self.repo.get_by_email(email)
        if result is None:
            raise ValueError("Пользователь с данным email не найден")
        return result

    async def get_by_family(self, family_id: int) -> list[ResponseUserSchema]:
        result = await self.repo.get_users_by_family_id(family_id)
        if result is None:
            return []
        return result

    async def register_user(self, data: CreateUserSchema) -> ResponseUserSchema:
        if await self.repo.get_by_email(data.email):
            raise ValueError("Пользователь с данным email уже зарегистрирован")
        return await self.repo.create(data)

    async def update(self, id: int, data: UpdateUserSchema) -> ResponseUserSchema:
        if not await self.repo.get(id):
            raise ValueError("Пользователь не найден")
        return await self.repo.update(data)

    async def delete(self, id: int) -> dict:
        user = await self.repo.delete(id)
        return {
            "result": f"Пользователь {user.username}, успешно удалён",
        }


class TransactionService(CRUDService):
    def __init__(self, repo: TransactionRepoDep):
        self.repo = repo

    async def get(self, id: int) -> ResponseTransactionSchema:
        transaction = await self.repo.get(id)
        if not transaction:
            raise ValueError("Транзвкция не найдена")
        return transaction

    async def get_all(
        self, skip: int = 0, limit: int = 20
    ) -> list[ResponseTransactionSchema]:
        return await self.repo.get_all()

    async def create(self, data: CreateTransactionSchema) -> ResponseTransactionSchema:
        return await self.repo.create(data)

    async def update(
        self, id: int, data: UpdateTransactionSchema
    ) -> ResponseTransactionSchema:
        return await self.repo.update(data)

    async def delete(self, id: int) -> dict:
        transaction = await self.repo.delete(id)
        return {
            "result": f"Транзакция {transaction.category} {transaction.amount} "
            f"{transaction.created_at}, успешно удалёнa",
        }

    async def get_whith_filters(self, data):
        return await self.repo.get_whith_fiters(data)


class FamilyService(CRUDService):
    def __init__(self, repo: FamilyRepoDep):
        self.repo = repo

    async def get(self, id: int) -> ResponseFamilySchema:
        family = await self.repo.get(id)
        if not family:
            raise ValueError("Семья не найдена")
        return family

    async def get_all(
        self, skip: int = 0, limit: int = 20
    ) -> list[ResponseFamilySchema]:
        return await self.repo.get_all()

    async def create(self, data: CreateFamilySchema) -> ResponseFamilySchema:
        return await self.repo.create(data)

    async def update(self, id: int, data: UpdateFamilySchema) -> ResponseFamilySchema:
        return await self.repo.update(data)

    async def delete(self, id: int) -> dict:
        family = await self.repo.delete(id)
        return {"result": f"Семья {family.name}, успешно удалена"}


class StatisticService:
    def __init__(
            self,
            user_stat_query: UserStatsQueryDep,
            family_stat: FamilyStatsQueryDep,
            user_transactions: UserTransactionsQueryDep,
            family_transactions: FamilyTransactionsQueryDep
    ):
        self.user_stat_query = user_stat_query
        self.family_stat = family_stat
        self.user_transactions = user_transactions
        self.family_transactions = family_transactions

    def _create_users_agregated_fields(self, data: UserTransactionsDTO) -> UserTransactionsResponse:

        categories_response: list[CategoryTransactionsResponse] = []
        user_amount = 0
        user_count = 0

        for category in data.categories:
            category_amount = 0
            category_count = 0

            for transaction in category.transactions:
                category_amount += transaction.amount
                category_count += 1

            categories_response.append(
                CategoryTransactionsResponse(
                    category_name=category.category_name,
                    count=category_count,
                    amount=category_amount,
                    transactions=category.transactions
                )
            )

            user_amount += category_amount
            user_count += category_count

        return UserTransactionsResponse(
            user_id=data.user_id,
            username=data.username,
            categories=categories_response,
            amount=user_amount,
            count=user_count,
        )


    def _create_family_agregated_fields(self, data: FamilyTransactionsDTO) -> FamilyTransactionsResponse:

        users_response: list[UserTransactionsResponse] = []
        family_amount = 0
        family_count = 0

        for user in data.users:
            response_user = self._create_users_agregated_fields(user)
            family_amount += response_user.amount
            family_count += response_user.count
            users_response.append(response_user)

        return FamilyTransactionsResponse(
            family_name=data.family_name,
            family_id=data.family_id,
            users=users_response,
            amount=family_amount,
            count=family_count
        )


    async def get_user_stats(self, schema: UserStatsRequest) -> UserStatsResponse:
        return await self.user_stat_query.execute(schema)


    async def get_family_stats(self, schema: FamilyStatsRequest) -> FamilyStatsResponse:
        return await self.family_stat.execute(schema)


    async def get_user_transactions(self, filters: TransactionRequest) -> UserTransactionsResponse:
        result = await self.user_transactions.execute(options=filters)
        return self._create_users_agregated_fields(result)


    async def get_family_transactions(self, filters: TransactionRequest) -> FamilyTransactionsResponse:
        result = await self.family_transactions.execute(options=filters)
        return self._create_family_agregated_fields(result)


    # async def get_family_statistis(
    #     self, settings: FamilyStatisticSettings
    # ) -> list[FamilyStatisticResponse]:
    #
    #     flat_data = await self.get_family_transactions(filters=settings)
    #
    #     levels = [
    #         Level(name="families", main="family_id", others=["family_name"]),
    #         Level(name="users", main="user_id", others=["username"]),
    #         Level(name="categories", main="category"),
    #     ]
    #
    #     builder = JsonTreeBuilder(levels=levels)
    #     result = builder.build_json_tree(flat_data=flat_data)
    #
    #     return [FamilyStatisticResponse.model_validate(row) for row in result]
    #
    # async def get_user_statistics(
    #     self, settings: UserStatisticSettings
    # ) -> list[UserStatisticResponse]:
    #
    #     flat_data = await self.get_user_transactions(filters=settings)
    #
    #     levels = [
    #         Level(name="users", main="user_id", others=["username"]),
    #         Level(name="categories", main="category"),
    #     ]
    #
    #     builder = JsonTreeBuilder(levels=levels)
    #     result = builder.build_json_tree(flat_data=flat_data)
    #
    #     return [UserStatisticResponse.model_validate(row) for row in result]


UserServiceDep = Annotated[UserService, Depends(UserService)]
TransactionServiceDep = Annotated[TransactionService, Depends(TransactionService)]
FamilyServiceDep = Annotated[FamilyService, Depends(FamilyService)]
StatisticServiceDep = Annotated[StatisticService, Depends(StatisticService)]
