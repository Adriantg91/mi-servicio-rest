from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class UserRecord(Base):
    __tablename__ = "user"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)


class TicketRecord(Base):
    __tablename__ = "ticket"
    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'in_progress', 'resolved', 'closed')",
            name="ck_ticket_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(String(4000), nullable=False)
    requester_id: Mapped[str] = mapped_column(
        String(100),
        ForeignKey("user.id", name="fk_ticket_requester_id_user"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    technician_id: Mapped[str | None] = mapped_column(String(100))
    response: Mapped[str | None] = mapped_column(String(4000))