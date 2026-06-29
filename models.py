from sqlalchemy.ext.declarative import as_declarative, declared_attr
from sqlalchemy.orm import class_mapper
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Time, Float, Text, ForeignKey, JSON, Numeric, Date, \
    TIMESTAMP, UUID, LargeBinary, text as text_sql, Interval
from sqlalchemy.types import Enum
from sqlalchemy.ext.declarative import declarative_base


@as_declarative()
class Base:
    id: int
    __name__: str

    # Auto-generate table name if not provided
    @declared_attr
    def __tablename__(cls):
        return cls.__name__.lower()

    # Generic to_dict() method
    def to_dict(self):
        """
        Converts the SQLAlchemy model instance to a dictionary, ensuring UUID fields are converted to strings.
        """
        result = {}
        for column in class_mapper(self.__class__).columns:
            value = getattr(self, column.key)
                # Handle UUID fields
            if isinstance(value, uuid.UUID):
                value = str(value)
            # Handle datetime fields
            elif isinstance(value, datetime):
                value = value.isoformat()  # Convert to ISO 8601 string
            # Handle Decimal fields
            elif isinstance(value, Decimal):
                value = float(value)

            result[column.key] = value
        return result




class CatalogVegetables(Base):
    __tablename__ = "catalog_vegetables"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name_marathi = Column(String)
    name_english = Column(String, nullable=True)
    unit_type = Column(String)
    is_active = Column(Integer, nullable=True)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class CommunityResidents(Base):
    __tablename__ = "community_residents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer)
    flat_number = Column(String)
    full_name = Column(String)
    phone_number = Column(String, nullable=True)
    role = Column(String, nullable=True)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class ProcurementCycles(Base):
    __tablename__ = "procurement_cycles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    week_label = Column(String)
    is_open = Column(Integer, nullable=True)
    starts_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    ends_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    closed_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class ProcurementItems(Base):
    __tablename__ = "procurement_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    cycle_id = Column(Integer)
    user_id = Column(Integer)
    vegetable_id = Column(Integer)
    quantity = Column(Float)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))
    updated_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String)
    password = Column(String)
    created_at_dt = Column(DateTime, nullable=True, server_default=text_sql("now()"))


