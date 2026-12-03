from datetime import date, datetime, UTC

from pydantic import BaseModel, Field, field_validator, model_validator


class DateValidator(BaseModel):
    from_date: date | None = None
    to_date: date | None = None

    @field_validator("from_date")
    @classmethod
    def validate_from_date(cls, from_date: date | None) -> date | None:
        """Проверяет начальную дату выборки."""
        if from_date is not None and from_date > datetime.now(UTC).date():
            raise ValueError("from_date can not be greater than today's date")
        return from_date

    @model_validator(mode="after")
    def validate_dates_order(self) -> DateValidator:
        """Проверяет конечную дату выборки"""
        if self.to_date is not None:
            if self.from_date is not None and self.to_date < self.from_date:
                raise ValueError("to_date can not be less than from_date")
            elif self.to_date > datetime.now(UTC).date():
                raise ValueError("to_date can not be greater than today's date")
        return self

#==========================================================================
#                           Request models
#==========================================================================

class StatsRequest(DateValidator):
    from_date: date | None = Field(
        None, description="Дата начала периода в формате YYYY-MM-DD."
    )
    to_date: date | None = Field(
        None, description="Дата конца периода в формате YYYY-MM-DD."
    )


class UserStatsRequest(StatsRequest):
    user_id: int


class FamilyStatsRequest(StatsRequest):
    family_id: int


class TransactionsRequest(StatsRequest):
    categories: list[str] | None =  Field(None, description="Список категорий")


class UserTransactionsRequest(TransactionsRequest):
    user_id: int


class FamilyTransactionsRequest(TransactionsRequest):
    family_id: int


#==========================================================================
#                          Statistics DTO
#==========================================================================

class CategoryTransactionDTO(BaseModel):
    category_name: str
    transactions: list[TransactionResponseMixin]


class UserTransactionsDTO(BaseModel):
    user_id: int
    username: str
    categories: list[CategoryTransactionDTO]


class FamilyTransactionsDTO(BaseModel):
    family_id: int
    family_name: str
    users: list[UserTransactionsDTO]

#==========================================================================
#                       Statistics Response
#==========================================================================
class UserStatsResponse(BaseModel):
    user_id: int
    username: str
    count: int
    amount: int


class FamilyStatsResponse(BaseModel):
    family_id: int
    family_name: str
    count: int
    amount: int
    users_stats: list[UserStatsResponse]


class TransactionResponseMixin(BaseModel):
    transaction_id: int
    amount: int
    created_at: datetime


class StatsResponseMixin(BaseModel):
    count: int
    amount: int


class CategoryTransactionsResponse(StatsResponseMixin, CategoryTransactionDTO):
    pass


class UserTransactionsResponse(StatsResponseMixin, UserTransactionsDTO):
    pass


class FamilyTransactionsResponse(StatsResponseMixin, FamilyTransactionsDTO):
    pass
