from fastapi import FastAPI
from contextlib import asynccontextmanager
from ticket_service.admin import setup_admin
from ticket_service.database.connection import create_db, engine
from ticket_service.routes.categories import router as categories_r
from ticket_service.routes.tickets import router as tickets_r
from ticket_service.routes.web import router as web_r


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db()
    yield


app = FastAPI(title="Билеты", lifespan=lifespan)

setup_admin(app, engine)


app.include_router(categories_r)
app.include_router(tickets_r)
app.include_router(web_r)
