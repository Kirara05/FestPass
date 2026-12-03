from pathlib import Path
from fastapi import APIRouter, Depends, Request, Form, HTTPException, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from ticket_service.database.connection import get_session
from ticket_service.models.db_models import TicketCategory, Ticket, PaymentTransaction
from ticket_service.routes.tickets import (
    get_ticket_by_id,
    ticket_upgrade,
    ticket_refund,
)
from ticket_service.models.schemas import TicketUpgradeRequest

router = APIRouter(tags=["Веб-интерфейс"])

web_path = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(web_path))


@router.get("/", response_class=HTMLResponse)
def home(request: Request, session: Session = Depends(get_session)):
    categories = session.exec(select(TicketCategory)).all()
    return templates.TemplateResponse(
        request=request, name="index.html", context={"categories": categories}
    )


@router.get("/buy/{category_id}", response_class=HTMLResponse)
def buy_ticket(
    category_id: int, request: Request, session: Session = Depends(get_session)
):
    category = session.get(TicketCategory, category_id)
    if not category:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Категория не найдена")
    return templates.TemplateResponse(
        request=request, name="buy.html", context={"category": category}
    )


@router.post("/buy/{category_id}", response_class=HTMLResponse)
def purchase_ticket(
    category_id: int,
    request: Request,
    session: Session = Depends(get_session),
    owner_name: str = Form(),
    email: str = Form(),
    phone: str = Form(),
    payment_system: str = Form(),
):
    category = session.get(TicketCategory, category_id)
    if not category:
        return templates.TemplateResponse(
            request=request,
            name="buy.html",
            context={"category": category, "error": "Категория не найдена!"},
        )
    if category.available_quota <= 0:
        return templates.TemplateResponse(
            request=request,
            name="buy.html",
            context={"category": category, "error": "Билеты закончились!"},
        )
    category.available_quota -= 1
    session.add(category)
    new_ticket = Ticket(
        category_id=category.id,
        owner_name=owner_name,
        email=email,
        phone=phone,
        price_paid=category.price,
    )
    session.add(new_ticket)
    session.flush()
    new_transaction = PaymentTransaction(
        ticket_id=new_ticket.id,
        payment_system=payment_system,
        amount=category.price,
        payment_status="SUCCESS",
    )
    session.add(new_transaction)
    session.commit()
    session.refresh(new_ticket)
    return templates.TemplateResponse(
        request=request,
        name="buy.html",
        context={"category": category, "ticket": new_ticket},
    )


@router.get("/my-ticket", response_class=HTMLResponse)
def get_my_ticket(
    request: Request,
    session: Session = Depends(get_session),
    ticket_id: int | None = None,
):
    ticket = None
    error = None
    upgrade_categories = None
    if ticket_id is not None:
        try:
            ticket = get_ticket_by_id(ticket_id=ticket_id, session=session)
            upgrade_categories = session.exec(
                select(TicketCategory).where(
                    TicketCategory.price > ticket.price_paid,
                    TicketCategory.available_quota > 0,
                )
            ).all()
        except HTTPException as e:
            error = e.detail
    return templates.TemplateResponse(
        request=request,
        name="my_ticket.html",
        context={
            "ticket": ticket,
            "upgrade_categories": upgrade_categories,
            "error": error,
        },
    )


@router.post("/my-ticket/{ticket_id}/upgrade", response_class=HTMLResponse)
def my_ticket_upgrade(
    ticket_id: int,
    request: Request,
    session: Session = Depends(get_session),
    new_category_name: str = Form(),
    payment_system=Form(default="СБП"),
):
    ticket = None
    error = None
    message = None
    upgrade_categories = []
    try:
        upgrade_data = TicketUpgradeRequest(
            new_category_name=new_category_name, payment_system=payment_system
        )
        ticket = ticket_upgrade(
            ticket_id=ticket_id, upgrade_data=upgrade_data, session=session
        )
        message = "Категория билета успешно повышена!"
    except HTTPException as e:
        error = e.detail
    if ticket:
        upgrade_categories = session.exec(
            select(TicketCategory).where(
                TicketCategory.price > ticket.price_paid,
                TicketCategory.available_quota > 0,
            )
        ).all()
    return templates.TemplateResponse(
        request=request,
        name="my_ticket.html",
        context={
            "ticket": ticket,
            "upgrade_categories": upgrade_categories,
            "error": error,
            "message": message,
        },
    )


@router.post("/my-ticket/{ticket_id}/refund", response_class=HTMLResponse)
def my_ticket_refund(
    ticket_id: int, request: Request, session: Session = Depends(get_session)
):
    ticket = None
    error = None
    message = None
    try:
        ticket = ticket_refund(ticket_id=ticket_id, session=session)
        message = "Возврат прошел успешно!"
    except HTTPException as e:
        error = e.detail
    return templates.TemplateResponse(
        request=request,
        name="my_ticket.html",
        context={"ticket": ticket, "error": error, "message": message, "error": error},
    )
