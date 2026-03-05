from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Annotated

from app.database import get_db
from app import models, schemas, auth
from app.dependencies import get_current_active_user

router = APIRouter(prefix="/auth", tags=["Аутентификация"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=schemas.UserResponse)
async def register(user_data: schemas.UserCreate, db: Annotated[Session, Depends(get_db)]):
    """Регистрация нового пользователя"""
    existing_email = db.query(models.User).filter(models.User.email == user_data.email).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="Email уже зарегистрирован")
    
    existing_username = db.query(models.User).filter(models.User.username == user_data.username).first()
    if existing_username:
        raise HTTPException(status_code=400, detail="Имя пользователя уже занято")
    
    hashed_password = auth.get_password_hash(user_data.password)
    db_user = models.User(
        email=user_data.email,
        username=user_data.username,
        password_hash=hashed_password
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return db_user


@router.post("/login", response_model=schemas.Token)
async def login(form_data: schemas.UserCreate, db: Annotated[Session, Depends(get_db)]):
    """Вход в систему"""
    user = db.query(models.User).filter(models.User.email == form_data.email).first()
    
    if not user or not auth.verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = auth.create_access_token(data={"sub": str(user.id)})
    
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(current_user: Annotated[models.User, Depends(get_current_active_user)]):
    """Выход из системы (на клиенте удаляется токен)"""
    return {"message": "Успешный выход"}