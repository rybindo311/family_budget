from fastapi import FastAPI, Query, Path

from src.schemas.base import ResponseUserSchema
from src.schemas.statistic_schemas import (
    TransactionsRequest, UserTransactionsRequest, FamilyTransactionsRequest, UserTransactionsResponse,
    FamilyTransactionsResponse, StatsRequest, UserStatsResponse, UserStatsRequest, FamilyStatsRequest,
    FamilyStatsResponse)
from src.services import StatisticServiceDep, UserServiceDep

app = FastAPI()


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/user/{user_id}")
async def get_user_by_id(servise: UserServiceDep, user_id: int) -> ResponseUserSchema:
    return await servise.get_by_id(user_id)


@app.post("/user/{user_id}/stats")
async def get_user_stats(
        service: StatisticServiceDep,
        user_id: int,
        filters: StatsRequest = Query()
) -> UserStatsResponse:
    return await service.get_user_stats(
        UserStatsRequest(
            user_id=user_id,
            from_date=filters.from_date,
            to_date=filters.to_date
        )
    )


@app.get("/user/{user_id}/transactions")
async def get_user_transactions(
        service: StatisticServiceDep,
        user_id: int = Path(...),
        filters: TransactionsRequest = Query()
) -> UserTransactionsResponse:
    return await service.get_user_transactions(
        UserTransactionsRequest(
            user_id=user_id,
            categories=filters.categories,
            from_date=filters.from_date,
            to_date=filters.to_date
        )
    )


@app.post("/family/{user_id}/stats")
async def get_family_stats(
        service: StatisticServiceDep,
        family_id: int = Path(...),
        filters: StatsRequest = Query()
) -> FamilyStatsResponse:
    return await service.get_family_stats(
        FamilyStatsRequest(
            family_id=family_id,
            from_date=filters.from_date,
            to_date=filters.to_date
        )
    )


@app.get("/family/{family_id}/transactions")
async def get_family_transactions(
        service: StatisticServiceDep,
        family_id: int,
        filters: TransactionsRequest = Query()
) -> FamilyTransactionsResponse:
    return await service.get_family_transactions(
        FamilyTransactionsRequest(
            family_id=family_id,
            categories=filters.categories,
            from_date=filters.from_date,
            to_date=filters.to_date
        )
    )


# @app.get("/stats/user/statistics")
# async def get_user_statistics(
#     service: StatisticServiceDep, settings: UserStatisticSettings = Query()
# ) -> list[UserStatisticResponse]:
#     return await service.get_user_statistics(settings)


# @app.get("/stats/family/statistics")
# async def get_family_statistics(
#     service: StatisticServiceDep, settings: FamilyStatisticSettings = Query()
# ) -> list[FamilyStatisticResponse]:
#     return await service.get_family_statistis(settings)
