from fastapi import APIRouter, Depends, status, HTTPException
from ticket_service.models.schemas import (
    TicketCategoryRead,
    TicketCategoryCreate,
    TicketCategoryUpdate,
)
from ticket_service.models.db_models import TicketCategory
from ticket_service.database.connection import get_session
from sqlmodel import Session, select

router = APIRouter(prefix="/categories", tags=["Категории билетов"])


@router.get("/", response_model=list[TicketCategoryRead])
def ticket_category(session: Session = Depends(get_session)):
    statement = select(TicketCategory)
    categories = session.exec(statement).all()
    return categories


@router.get("/{category_id}", response_model=TicketCategoryRead)
def get_one_category(category_id: int, session: Session = Depends(get_session)):
    category = session.get(TicketCategory, category_id)
    if not category:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="Категории с таким ID не найдено"
        )
    return category


@router.post(
    "/", response_model=TicketCategoryRead, status_code=status.HTTP_201_CREATED
)
def ticket_category_create(
    category_data: TicketCategoryCreate, session: Session = Depends(get_session)
):
    statement = select(TicketCategory).where(TicketCategory.name == category_data.name)
    category = session.exec(statement).first()
    if category:
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="Такая категория уже существует"
        )
    new_category = TicketCategory(
        **category_data.model_dump(), available_quota=category_data.total_quota
    )
    session.add(new_category)
    session.commit()
    session.refresh(new_category)
    return new_category


@router.patch("/{category_id}", response_model=TicketCategoryRead)
def ticket_category_update(
    category_id: int,
    category_data: TicketCategoryUpdate,
    session: Session = Depends(get_session),
):
    category = session.get(TicketCategory, category_id)
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Категория с таким ID не найдена",
        )
    update_data = category_data.model_dump(exclude_unset=True)
    if "name" in update_data and update_data["name"] != category.name:
        statement = select(TicketCategory).where(
            TicketCategory.name == update_data["name"]
        )
        dubl_name = session.exec(statement).first()
        if dubl_name:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                detail="Категория с таким названием уже существует",
            )
    for key, value in update_data.items():
        setattr(category, key, value)
    if category.available_quota > category.total_quota:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            detail="Количество доступных билетов превышает общий лимит",
        )
    session.add(category)
    session.commit()
    session.refresh(category)
    return category
