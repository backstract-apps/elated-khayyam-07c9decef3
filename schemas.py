from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class CatalogVegetables(BaseModel):
    name_marathi: str
    name_english: Optional[str]=None
    unit_type: str
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadCatalogVegetables(BaseModel):
    name_marathi: str
    name_english: Optional[str]=None
    unit_type: str
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class CommunityResidents(BaseModel):
    user_id: int
    flat_number: str
    full_name: str
    phone_number: Optional[str]=None
    role: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadCommunityResidents(BaseModel):
    user_id: int
    flat_number: str
    full_name: str
    phone_number: Optional[str]=None
    role: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ProcurementCycles(BaseModel):
    week_label: str
    is_open: Optional[Union[int, float]]=None
    starts_at_dt: Optional[Any]=None
    ends_at_dt: Optional[Any]=None
    closed_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadProcurementCycles(BaseModel):
    week_label: str
    is_open: Optional[Union[int, float]]=None
    starts_at_dt: Optional[Any]=None
    ends_at_dt: Optional[Any]=None
    closed_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ProcurementItems(BaseModel):
    cycle_id: int
    user_id: int
    vegetable_id: int
    quantity: float
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadProcurementItems(BaseModel):
    cycle_id: int
    user_id: int
    vegetable_id: int
    quantity: float
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostCommunityResidents(BaseModel):
    user_id: int = Field(...)
    flat_number: str = Field(..., max_length=20)
    full_name: str = Field(..., max_length=100)
    phone_number: Optional[str]=None
    role: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCommunityResidentsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: int = Field(...)
    flat_number: str = Field(..., max_length=20)
    full_name: str = Field(..., max_length=100)
    phone_number: Optional[str]=None
    role: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostProcurementItems(BaseModel):
    cycle_id: int = Field(...)
    user_id: int = Field(...)
    vegetable_id: int = Field(...)
    quantity: Any = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostProcurementCycles(BaseModel):
    week_label: str = Field(..., max_length=50)
    is_open: Optional[int]=None
    starts_at_dt: Optional[str]=None
    ends_at_dt: Optional[str]=None
    closed_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProcurementCyclesId(BaseModel):
    id: str = Field(..., max_length=100)
    week_label: str = Field(..., max_length=50)
    is_open: Optional[Union[int, float]]=None
    starts_at_dt: Optional[str]=None
    ends_at_dt: Optional[str]=None
    closed_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProcurementItemsId(BaseModel):
    id: str = Field(..., max_length=100)
    cycle_id: Union[int, float] = Field(...)
    user_id: Union[int, float] = Field(...)
    vegetable_id: Union[int, float] = Field(...)
    quantity: Any = Field(...)
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostCatalogVegetables(BaseModel):
    name_marathi: str = Field(..., max_length=100)
    name_english: Optional[str]=None
    unit_type: str = Field(..., max_length=20)
    is_active: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCatalogVegetablesId(BaseModel):
    id: str = Field(..., max_length=100)
    name_marathi: str = Field(..., max_length=100)
    name_english: Optional[str]=None
    unit_type: str = Field(..., max_length=20)
    is_active: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetCommunityResidentsIdQueryParams(BaseModel):
    """Query parameter validation for get_community_residents_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCommunityResidentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_community_residents_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProcurementItemsIdQueryParams(BaseModel):
    """Query parameter validation for get_procurement_items_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProcurementCyclesIdQueryParams(BaseModel):
    """Query parameter validation for get_procurement_cycles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCatalogVegetablesIdQueryParams(BaseModel):
    """Query parameter validation for get_catalog_vegetables_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProcurementCyclesIdQueryParams(BaseModel):
    """Query parameter validation for delete_procurement_cycles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProcurementItemsIdQueryParams(BaseModel):
    """Query parameter validation for delete_procurement_items_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCatalogVegetablesIdQueryParams(BaseModel):
    """Query parameter validation for delete_catalog_vegetables_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
