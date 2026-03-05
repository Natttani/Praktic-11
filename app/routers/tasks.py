from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Annotated, List

from app.database import get_db
from app import models, schemas
from app.dependencies import get_current_active_user, check_project_owner

router = APIRouter(tags=["Задачи"])


@router.get("/projects/{project_id}/tasks/", response_model=List[schemas.TaskResponse])
async def get_tasks(
    project_id: int,
    current_user: Annotated[models.User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """Получение списка задач проекта"""
    check_project_owner(project_id, current_user.id, db)
    
    tasks = db.query(models.Task).filter(models.Task.project_id == project_id).all()
    
    result = []
    for task in tasks:
        task_dict = {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "project_id": task.project_id,
            "assignee_id": task.assignee_id,
            "assignee_username": task.assignee.username if task.assignee else None,
            "created_at": task.created_at,
            "updated_at": task.updated_at
        }
        result.append(task_dict)
    
    return result


@router.post("/projects/{project_id}/tasks/", status_code=status.HTTP_201_CREATED, response_model=schemas.TaskResponse)
async def create_task(
    project_id: int,
    task_data: schemas.TaskCreate,
    current_user: Annotated[models.User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """Создание новой задачи в проекте"""
    check_project_owner(project_id, current_user.id, db)
    
    if task_data.assignee_id:
        assignee = db.query(models.User).filter(models.User.id == task_data.assignee_id).first()
        if not assignee:
            raise HTTPException(status_code=400, detail="Исполнитель не найден")
    
    db_task = models.Task(
        title=task_data.title,
        description=task_data.description,
        project_id=project_id,
        assignee_id=task_data.assignee_id,
        status="todo" 
    )
    
    db.add(db_task)
    db.commit()
    db.refresh(db_task)

    task_dict = {
        "id": db_task.id,
        "title": db_task.title,
        "description": db_task.description,
        "status": db_task.status,
        "project_id": db_task.project_id,
        "assignee_id": db_task.assignee_id,
        "assignee_username": db_task.assignee.username if db_task.assignee else None,
        "created_at": db_task.created_at,
        "updated_at": db_task.updated_at
    }
    
    return task_dict


@router.patch("/tasks/{task_id}", response_model=schemas.TaskResponse)
async def update_task(
    task_id: int,
    task_data: schemas.TaskUpdate,
    current_user: Annotated[models.User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """Обновление задачи"""
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    check_project_owner(task.project_id, current_user.id, db)
    
    if task_data.assignee_id is not None:
        if task_data.assignee_id:
            assignee = db.query(models.User).filter(models.User.id == task_data.assignee_id).first()
            if not assignee:
                raise HTTPException(status_code=400, detail="Исполнитель не найден")
    
    update_data = task_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)
    
    db.commit()
    db.refresh(task)
    
    task_dict = {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "project_id": task.project_id,
        "assignee_id": task.assignee_id,
        "assignee_username": task.assignee.username if task.assignee else None,
        "created_at": task.created_at,
        "updated_at": task.updated_at
    }
    
    return task_dict


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    current_user: Annotated[models.User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """Удаление задачи"""
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    check_project_owner(task.project_id, current_user.id, db)
    
    db.delete(task)
    db.commit()
    
    return None