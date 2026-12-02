from fastapi import APIRouter, status, HTTPException, Depends
from ticket_service.models.schemas import (
    TicketUpgradeRequest,
    TicketPurchaseRequest,
    TicketRead,
)
from ticket_service.models.db_models import Ticket, TicketCategory, PaymentTransaction
from ticket_service.database.connection import get_session
from sqlmodel import Session, select
from datetime import datetime, timezone

router = APIRouter(prefix="/tickets", tags=["Билеты"])


@router.post("/", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
def ticket_purchase(
    purchase_data: TicketPurchaseRequest, session: Session = Depends(get_session)
):
    category = session.get(TicketCategory, purchase_data.category_id)
    if not category:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="Категории с таким ID не существует"
        )
    if category.available_quota <= 0:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="Билетов этой категории не осталось"
        )
    category.available_quota -= 1
    session.add(category)
    new_ticket = Ticket(
        category_id=purchase_data.category_id,
        owner_name=purchase_data.owner_name,
        email=purchase_data.email,
        phone=purchase_data.phone,
        price_paid=category.price,
    )
    session.add(new_ticket)
    session.flush()
    new_transaction = PaymentTransaction(
        ticket_id=new_ticket.id,
        payment_system=purchase_data.payment_system,
        amount=category.price,
        payment_status="SUCCESS",
    )
    session.add(new_transaction)
    session.commit()
    session.refresh(new_ticket)
    new_ticket_read = TicketRead(**new_ticket.model_dump(), category_name=category.name)
    return new_ticket_read


@router.get("/{ticket_id}", response_model=TicketRead)
def get_ticket_by_id(ticket_id: int, session: Session = Depends(get_session)):
    ticket = session.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="Билета с таким ID не найдено"
        )
    category = session.get(TicketCategory, ticket.category_id)
    ticket_read = TicketRead(**ticket.model_dump(), category_name=category.name)
    return ticket_read


@router.post("/{ticket_id}/upgrade", response_model=TicketRead)
def ticket_upgrade(
    ticket_id: int,
    upgrade_data: TicketUpgradeRequest,
    session: Session = Depends(get_session),
):
    ticket = session.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="Билета с таким ID не найдено"
        )
    if ticket.is_used == True:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="Нельзя повысить категорию использованного билета",
        )
    if ticket.status != "ACTIVE":
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="Нельзя повысить категорию неактивного билета",
        )
    old_category = session.get(TicketCategory, ticket.category_id)
    new_category = session.exec(
        select(TicketCategory).where(
            TicketCategory.name == upgrade_data.new_category_name.strip()
        )
    ).first()
    if not new_category:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            detail="Категория не найдена",
        )
    surcharge = new_category.price - ticket.price_paid
    if surcharge <= 0:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="Выберите более высокую категорию"
        )
    if new_category.available_quota == 0:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="Билеты этой категории распроданы"
        )
    ticket.category_id = new_category.id
    ticket.price_paid += surcharge
    ticket.updated_at = datetime.now(timezone.utc)
    old_category.available_quota += 1
    new_category.available_quota -= 1
    session.add(ticket)
    session.add(old_category)
    session.add(new_category)
    new_transaction = PaymentTransaction(
        ticket_id=ticket.id,
        payment_system=upgrade_data.payment_system,
        amount=surcharge,
        payment_status="SUCCESS",
    )
    session.add(new_transaction)
    session.commit()
    session.refresh(ticket)
    ticket_read = TicketRead(**ticket.model_dump(), category_name=new_category.name)
    return ticket_read


@router.post("/{ticket_id}/refund", response_model=TicketRead)
def ticket_refund(ticket_id: int, session: Session = Depends(get_session)):
    ticket = session.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="Билет с таким ID не найден"
        )
    if ticket.is_used == True:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="Нельзя вернуть использованный билет"
        )
    if ticket.status == "REFUNDED":
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="Билет был возвращён ранее"
        )
    if ticket.status == "BLOCKED":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Билет заблокирован")
    category = session.get(TicketCategory, ticket.category_id)
    category.available_quota += 1
    session.add(category)
    ticket.status = "REFUNDED"
    ticket.updated_at = datetime.now(timezone.utc)
    session.add(ticket)
    new_transaction = PaymentTransaction(
        ticket_id=ticket.id,
        payment_system="Возврат",
        amount=ticket.price_paid,
        payment_status="REFUNDED",
    )
    session.add(new_transaction)
    session.commit()
    session.refresh(ticket)
    ticket_read = TicketRead(**ticket.model_dump(), category_name=category.name)
    return ticket_read


@router.patch("/{ticket_id}/check-in", response_model=TicketRead)
def ticket_check_in(ticket_id: int, session: Session = Depends(get_session)):
    ticket = session.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="Билет с таким ID не найден"
        )
    if ticket.status != "ACTIVE":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Билет неактивен")
    if ticket.is_used == True:
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="По этому билету уже прошли"
        )
    ticket.is_used = True
    ticket.updated_at = datetime.now(timezone.utc)
    session.add(ticket)
    session.commit()
    session.refresh(ticket)
    category = session.get(TicketCategory, ticket.category_id)
    ticket_read = TicketRead(**ticket.model_dump(), category_name=category.name)
    return ticket_read


@router.patch("/{ticket_id}/block", response_model=TicketRead)
def ticket_block(ticket_id: int, session: Session = Depends(get_session)):
    ticket = sssion.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="Билет с таким ID не найден"
        )
    if ticket.status == "BLOCKED":
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="Билет уже заблокирован"
        )
    ticket.status = "BLOCKED"
    ticket.update_at = datetime.now(timezone.utc)
    session.add(ticket)
    session.commit()
    session.refresh(ticket)
    category = session.get(TicketCategory, ticket.category_id)
    ticket_read = TicketRead(**ticket.model_dump(), category_name=category.name)
    return ticket_read
