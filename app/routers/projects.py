from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Annotated, List

from app.database import get_db
from app import models, schemas
from app.dependencies import get_current_active_user, check_project_owner

router = APIRouter(prefix="/projects", tags=["Проекты"])


@router.get("/", response_model=List[schemas.ProjectListItem])
async def get_projects(
    current_user: Annotated[models.User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """Получение списка проектов пользователя с количеством задач"""
    projects = db.query(
        models.Project,
        func.count(models.Task.id).label("task_count")
    ).outerjoin(
        models.Task, models.Task.project_id == models.Project.id
    ).filter(
        models.Project.owner_id == current_user.id
    ).group_by(
        models.Project.id
    ).order_by(
        models.Project.created_at.desc()
    ).all()
    
    result = []
    for project, task_count in projects:
        project_dict = {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "owner_id": project.owner_id,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
            "task_count": task_count
        }
        result.append(project_dict)
    
    return result


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=schemas.ProjectResponse)
async def create_project(
    project_data: schemas.ProjectCreate,
    current_user: Annotated[models.User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """Создание нового проекта"""
    db_project = models.Project(
        name=project_data.name,
        description=project_data.description,
        owner_id=current_user.id
    )
    
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    
    return db_project


@router.get("/{project_id}", response_model=schemas.ProjectWithTasks)
async def get_project(
    project_id: int,
    current_user: Annotated[models.User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)]
):
    """Получение детальной информации о проекте со списком задач"""
    project = check_project_owner(project_id, current_user.id, db)
    
    tasks = db.query(models.Task).filter(models.Task.project_id == project_id).all()
    
    project_dict = {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "owner_id": project.owner_id,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "tasks": tasks
    }
    
    return project_dict