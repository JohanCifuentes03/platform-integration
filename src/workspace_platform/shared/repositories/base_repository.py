"""
Base Repository

Generic async repository with CRUD operations.
Extend this class for entity-specific repositories.
"""
from typing import Generic, TypeVar, Optional, List, Type, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel

from workspace_platform.shared.database import Base

# Type variables for generic repository
ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class BaseRepository(Generic[ModelType]):
    """
    Generic async repository with common CRUD operations.
    
    Usage:
        class UserRepository(BaseRepository[UserModel]):
            def __init__(self, db: AsyncSession):
                super().__init__(UserModel, db)
    """
    
    def __init__(self, model: Type[ModelType], db: AsyncSession):
        self.model = model
        self.db = db
    
    async def get_by_id(self, id: str) -> Optional[ModelType]:
        """Get a single record by ID."""
        result = await self.db.execute(
            select(self.model).where(self.model.id == id)
        )
        return result.scalar_one_or_none()
    
    async def get_all(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        """Get all records with pagination."""
        result = await self.db.execute(
            select(self.model).offset(skip).limit(limit)
        )
        return list(result.scalars().all())
    
    async def create(self, obj_data: dict) -> ModelType:
        """
        Create a new record.
        
        Args:
            obj_data: Dictionary of field values
        
        Returns:
            Created model instance
        """
        db_obj = self.model(**obj_data)
        self.db.add(db_obj)
        await self.db.flush()
        await self.db.refresh(db_obj)
        return db_obj
    
    async def update(self, db_obj: ModelType, update_data: dict) -> ModelType:
        """
        Update an existing record.
        
        Args:
            db_obj: Existing model instance
            update_data: Dictionary of fields to update
        
        Returns:
            Updated model instance
        """
        for field, value in update_data.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)
        await self.db.flush()
        await self.db.refresh(db_obj)
        return db_obj
    
    async def delete(self, id: str) -> bool:
        """
        Delete a record by ID.
        
        Returns:
            True if deleted, False if not found
        """
        result = await self.db.execute(
            select(self.model).where(self.model.id == id)
        )
        obj = result.scalar_one_or_none()
        if obj is None:
            return False
        await self.db.delete(obj)
        await self.db.flush()
        return True
    
    async def count(self) -> int:
        """Get total count of records."""
        result = await self.db.execute(
            select(func.count()).select_from(self.model)
        )
        return result.scalar_one()
    
    async def exists(self, id: str) -> bool:
        """Check if a record exists by ID."""
        result = await self.db.execute(
            select(self.model.id).where(self.model.id == id)
        )
        return result.scalar_one_or_none() is not None
