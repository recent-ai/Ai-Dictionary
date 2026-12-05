import uuid
from collections.abc import AsyncGenerator
from datetime import datetime

from dotenv import load_dotenv
from fastapi import Depends
from fastapi_users_db_sqlalchemy import (
    SQLAlchemyBaseUserTableUUID,
    SQLAlchemyUserDatabase,
)
from sqlalchemy import (
    DDL,
    DateTime,
    ForeignKey,
    Index,
    String,
    event,
    func,
    inspect,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from backend.services.authentication.config import account_database_url

load_dotenv()

DATABASE_URL = account_database_url()


class Base(DeclarativeBase):
    pass


class User(SQLAlchemyBaseUserTableUUID, Base):
    username: Mapped[str | None] = mapped_column(String(32))


USERNAME_INDEX = Index("uq_user_username", func.lower(User.username), unique=True)


class AccountDatabase(SQLAlchemyUserDatabase[User, uuid.UUID]):
    async def get_by_username(self, username: str) -> User | None:
        result = await self.session.execute(
            select(User).where(func.lower(User.username) == username.lower())
        )
        return result.scalar_one_or_none()


class SavedPost(Base):
    """
    A user's bookmark, stored in the same database as the users.

    The post itself lives in Supabase (a different database), so `post_id` is a
    bare UUID with no foreign key: a cross-database constraint is not possible,
    and enforcing existence would need the backend to hold a Supabase service
    key just to validate an id. The frontend already reads posts from Supabase
    with the publishable key, so a stale id simply drops out of the saved list
    when the rows are matched.

    The composite primary key does the important work: saving the same post
    twice is a no-op instead of a duplicate row, without a lookup first.
    """

    __tablename__ = "saved_posts"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("user.id", ondelete="CASCADE"),
        primary_key=True,
    )
    post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class LikedPost(Base):
    __tablename__ = "liked_posts"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("user.id", ondelete="CASCADE"), primary_key=True
    )
    post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, index=True
    )


# Account tables can share a database with Supabase. Only the API exposes likes.
event.listen(
    LikedPost.__table__,
    "after_create",
    DDL("ALTER TABLE %(fullname)s ENABLE ROW LEVEL SECURITY"),
)


engine = create_async_engine(DATABASE_URL)
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)


def _prepare_account_schema(conn: Connection) -> None:
    Base.metadata.create_all(conn)
    schema = inspect(conn)
    if not any(
        column["name"] == "username"
        for column in schema.get_columns(User.__tablename__)
    ):
        conn.execute(text('ALTER TABLE "user" ADD COLUMN username VARCHAR(32)'))
    if not any(
        index["name"] == USERNAME_INDEX.name
        for index in schema.get_indexes(User.__tablename__)
    ):
        USERNAME_INDEX.create(conn)


async def create_db_and_tables():
    async with engine.begin() as conn:
        # Serialize the schema upgrade when multiple API processes start together.
        await conn.execute(text("SELECT pg_advisory_xact_lock(761924310541720001)"))
        await conn.run_sync(_prepare_account_schema)


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session


async def get_user_db(session: AsyncSession = Depends(get_async_session)):  # noqa: B008
    yield AccountDatabase(session, User)
