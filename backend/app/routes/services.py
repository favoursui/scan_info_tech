"""
Public read + Admin CRUD for services + booking endpoint.
"""
from datetime import datetime
from fastapi import APIRouter, BackgroundTasks, Query, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.dependencies import get_current_admin
from app.models.user import User
from app.models.service import Booking, Service
from app.schemas.service import ServiceCreate, ServiceUpdate, ServiceOut
from app.utils.email import send_booking_email
from app.config import get_settings

router = APIRouter(prefix="/services", tags=["Services"])
settings = get_settings()


class BookingRequest(BaseModel):
    service_name: str = Field(min_length=1, max_length=255)
    client_name: str = Field(min_length=1, max_length=255)
    client_email: EmailStr
    client_phone: str | None = Field(None, max_length=50)
    message: str | None = Field(None, max_length=2000)


@router.get("", response_model=list[ServiceOut])
def list_services(db: Session = Depends(get_db), limit: int | None = Query(None, ge=1)):
    return db.query(Service).order_by(Service.created_at.desc(), Service.id.desc()).limit(limit).all()


class BookingOut(BookingRequest):
    id: int
    created_at: datetime


@router.get("/bookings", response_model=list[BookingOut])
def list_bookings(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    return db.query(Booking).order_by(Booking.id.desc()).offset(skip).limit(limit).all()


@router.get("/{service_id}", response_model=ServiceOut)
def get_service(service_id: int, db: Session = Depends(get_db)):
    service = db.get(Service, service_id)
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    return service


def _save_service(service: Service, db: Session) -> Service:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A service with this name already exists") from exc
    db.refresh(service)
    return service


@router.post("", response_model=ServiceOut, status_code=201)
def create_service(
    payload: ServiceCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    service = Service(**payload.model_dump())
    db.add(service)
    return _save_service(service, db)


@router.put("/{service_id}", response_model=ServiceOut)
def update_service(
    service_id: int,
    payload: ServiceUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    service = db.get(Service, service_id)
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(service, field, value)
    return _save_service(service, db)


@router.delete("/{service_id}")
def delete_service(
    service_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    service = db.get(Service, service_id)
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    db.delete(service)
    db.commit()
    return {"detail": f"Service '{service.name}' deleted"}


@router.post("/book")
def book_service(payload: BookingRequest, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    details = payload.model_dump()
    db.add(Booking(**details))
    db.commit()
    tasks.add_task(send_booking_email, **details, admin_email=settings.mail_from)
    return {"detail": "Booking submitted successfully. We'll be in touch soon!"}
