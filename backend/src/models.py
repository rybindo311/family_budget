from datetime import datetime, UTC
from typing import Annotated, TypeVar, ClassVar, Optional

from sqlalchemy import DateTime, ForeignKey, String, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

intpk = Annotated[int, mapped_column(primary_key=True)]
str_50 = Annotated[str, 50]
str_100 = Annotated[str, 100]


class Base(DeclarativeBase):
    type_annotation_map: ClassVar[dict] = {str_50: String(50), str_100: String(100)}

    repr_cols_num = 3
    repr_cols = tuple()

    def __repr__(self):
        """Relationships не используются в repr(), т.к. могут вести к неожиданным подгрузкам"""
        cols = []
        for idx, col in enumerate(self.__table__.columns.keys()):
            if col in self.repr_cols or idx < self.repr_cols_num:
                cols.append(f"{col}={getattr(self, col)}")

        return f"<{self.__class__.__name__} {', '.join(cols)}>"


class User(Base):
    __tablename__ = "users"
    id: Mapped[intpk]
    username: Mapped[str_50]
    email: Mapped[str_100]
    password: Mapped[str_50]
    family_id: Mapped[int | None] = mapped_column(
        ForeignKey(column="families.id", ondelete="SET NULL"), nullable=True
    )
    is_admin: Mapped[bool] = mapped_column(default=False)

    family: Mapped[Optional["Family"]] = relationship(
        "Family", back_populates="users", foreign_keys=[family_id]
    )

    transactions: Mapped[list[Transaction]] = relationship(
        "Transaction", back_populates="user", foreign_keys="[Transaction.user_id]"
    )

    stats: Mapped["UserStats"] = relationship(
        "UserStats",
        primaryjoin="User.id == UserStats.user_id",
        foreign_keys="[UserStats.user_id]",
        viewonly=True
    )

    repr_cols_num = 2


class Family(Base):
    __tablename__ = "families"
    id: Mapped[intpk]
    name: Mapped[str_50]
    admin_id: Mapped[int] = mapped_column(ForeignKey(column="users.id"), nullable=True)
    is_active: Mapped[bool]

    admin: Mapped[Optional["User"]] = relationship("User", foreign_keys=[admin_id])

    users: Mapped[list["User"]] = relationship(
        "User", back_populates="family", foreign_keys=[User.family_id]
    )

    stats: Mapped["FamilyStats"] = relationship(
        "FamilyStats",
        primaryjoin="Family.id == FamilyStats.family_id",
        foreign_keys="[FamilyStats.family_id]",
        viewonly=True
    )

    repr_cols_num = 2


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[intpk]
    user_id: Mapped[int] = mapped_column(ForeignKey(column="users.id"))
    category: Mapped[str_50]
    amount: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.now(UTC), nullable=False
    )

    user: Mapped["User"] = relationship(
        "User", back_populates="transactions", foreign_keys=[user_id]
    )

    repr_cols_num = 0
    repr_cols = ("user_id", "category", "amount")


class FamilyStats(Base):
    __tablename__ = "family_stats"

    __table__ = (
        select(
            User.family_id.label("family_id"),
            func.count(Transaction.id).label("count"),
            func.sum(Transaction.amount).label("total"),
        )
        .join(Transaction, User.id == Transaction.user_id)
        .group_by(User.family_id)
        .subquery()
    )

    __mapper_args__ = {
        "primary_key": [__table__.c.family_id]
    }


class UserStats(Base):
    __tablename__ = "user_stats"

    __table__ = (
        select(
            Transaction.user_id.label("user_id"),
            func.count(Transaction.id).label("count"),
            func.sum(Transaction.amount).label("total"),
        )
        .group_by(Transaction.user_id)
        .subquery()
    )

    __mapper_args__ = {
        "primary_key": [__table__.c.user_id]
    }


ModelType = TypeVar("ModelType", bound=Base)
