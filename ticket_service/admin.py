from sqladmin import Admin, ModelView
from ticket_service.models.db_models import *


class TicketCategoryAdmin(ModelView, model=TicketCategory):
    name = "Категория билетов"
    name_plural = "Категории билетов"
    column_list = [
        TicketCategory.id,
        TicketCategory.name,
        TicketCategory.price,
        TicketCategory.total_quota,
        TicketCategory.available_quota,
    ]
    icon = "fa-solid fa-tags"


class TicketAdmin(ModelView, model=Ticket):
    name = "Держатель билета"
    name_plural = "Билеты"
    column_list = [
        Ticket.id,
        Ticket.category_id,
        Ticket.owner_name,
        Ticket.email,
        Ticket.phone,
        Ticket.status,
        Ticket.is_used,
    ]
    icon = "fa-solid fa-ticket"


class PaymentTransactionAdmin(ModelView, model=PaymentTransaction):
    name = "Транзакция"
    name_plural = "Транзакции"
    column_list = [
        PaymentTransaction.id,
        PaymentTransaction.ticket_id,
        PaymentTransaction.amount,
        PaymentTransaction.payment_system,
        PaymentTransaction.payment_status,
        PaymentTransaction.transaction_time,
    ]
    icon = "fa-solid fa-coins"


def setup_admin(app, engine):
    admin = Admin(app, engine, title="FestPass - билеты")
    admin.add_view(TicketCategoryAdmin)
    admin.add_view(TicketAdmin)
    admin.add_view(PaymentTransactionAdmin)
    return admin
