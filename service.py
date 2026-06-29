from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """LcIRy4WPN9LcBmRjbyspF3kuGq495-GOIzpKwAXkxjo="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_community_residents(
    request: Request,
    db: Session,
):

    query = db.query(models.CommunityResidents)

    community_residents_all = query.all()
    community_residents_all = (
        [new_data.to_dict() for new_data in community_residents_all]
        if community_residents_all
        else community_residents_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"community_residents_all": community_residents_all},
    }
    return res


async def get_community_residents_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CommunityResidents)
    query = query.filter(and_(models.CommunityResidents.id == id))

    community_residents_one = query.first()

    community_residents_one = (
        (
            community_residents_one.to_dict()
            if hasattr(community_residents_one, "to_dict")
            else vars(community_residents_one)
        )
        if community_residents_one
        else community_residents_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"community_residents_one": community_residents_one},
    }
    return res


async def post_community_residents(
    request: Request,
    db: Session,
    raw_data: schemas.PostCommunityResidents,
):
    user_id: Union[int, float] = raw_data.user_id
    flat_number: str = raw_data.flat_number
    full_name: str = raw_data.full_name
    phone_number: str = raw_data.phone_number
    role: str = raw_data.role
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "role": role,
        "user_id": user_id,
        "full_name": full_name,
        "flat_number": flat_number,
        "phone_number": phone_number,
        "created_at_dt": created_at_dt,
    }
    new_community_residents = models.CommunityResidents(**record_to_be_added)
    db.add(new_community_residents)
    db.commit()
    db.refresh(new_community_residents)
    community_residents_inserted_record = new_community_residents.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "community_residents_inserted_record": community_residents_inserted_record
        },
    }
    return res


async def put_community_residents_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCommunityResidentsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    flat_number: str = raw_data.flat_number
    full_name: str = raw_data.full_name
    phone_number: str = raw_data.phone_number
    role: str = raw_data.role
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.CommunityResidents)
    query = query.filter(and_(models.CommunityResidents.id == id))
    community_residents_edited_record = query.first()

    if community_residents_edited_record:
        for key, value in {
            "id": id,
            "role": role,
            "user_id": user_id,
            "full_name": full_name,
            "flat_number": flat_number,
            "phone_number": phone_number,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(community_residents_edited_record, key, value)

        db.commit()

        db.refresh(community_residents_edited_record)

        community_residents_edited_record = (
            community_residents_edited_record.to_dict()
            if hasattr(community_residents_edited_record, "to_dict")
            else vars(community_residents_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "community_residents_edited_record": community_residents_edited_record
        },
    }
    return res


async def delete_community_residents_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CommunityResidents)
    query = query.filter(and_(models.CommunityResidents.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        community_residents_deleted = record_to_delete.to_dict()
    else:
        community_residents_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"community_residents_deleted": community_residents_deleted},
    }
    return res


async def get_procurement_cycles(
    request: Request,
    db: Session,
):

    query = db.query(models.ProcurementCycles)

    procurement_cycles_all = query.all()
    procurement_cycles_all = (
        [new_data.to_dict() for new_data in procurement_cycles_all]
        if procurement_cycles_all
        else procurement_cycles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"procurement_cycles_all": procurement_cycles_all},
    }
    return res


async def get_procurement_items(
    request: Request,
    db: Session,
):

    query = db.query(models.ProcurementItems)

    procurement_items_all = query.all()
    procurement_items_all = (
        [new_data.to_dict() for new_data in procurement_items_all]
        if procurement_items_all
        else procurement_items_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"procurement_items_all": procurement_items_all},
    }
    return res


async def get_procurement_items_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ProcurementItems)
    query = query.filter(and_(models.ProcurementItems.id == id))

    procurement_items_one = query.first()

    procurement_items_one = (
        (
            procurement_items_one.to_dict()
            if hasattr(procurement_items_one, "to_dict")
            else vars(procurement_items_one)
        )
        if procurement_items_one
        else procurement_items_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"procurement_items_one": procurement_items_one},
    }
    return res


async def get_procurement_cycles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ProcurementCycles)
    query = query.filter(and_(models.ProcurementCycles.id == id))

    procurement_cycles_one = query.first()

    procurement_cycles_one = (
        (
            procurement_cycles_one.to_dict()
            if hasattr(procurement_cycles_one, "to_dict")
            else vars(procurement_cycles_one)
        )
        if procurement_cycles_one
        else procurement_cycles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"procurement_cycles_one": procurement_cycles_one},
    }
    return res


async def post_procurement_items(
    request: Request,
    db: Session,
    raw_data: schemas.PostProcurementItems,
):
    cycle_id: Union[int, float] = raw_data.cycle_id
    user_id: Union[int, float] = raw_data.user_id
    vegetable_id: Union[int, float] = raw_data.vegetable_id
    quantity: float = raw_data.quantity
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "cycle_id": cycle_id,
        "quantity": quantity,
        "vegetable_id": vegetable_id,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_procurement_items = models.ProcurementItems(**record_to_be_added)
    db.add(new_procurement_items)
    db.commit()
    db.refresh(new_procurement_items)
    procurement_items_inserted_record = new_procurement_items.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "procurement_items_inserted_record": procurement_items_inserted_record
        },
    }
    return res


async def post_procurement_cycles(
    request: Request,
    db: Session,
    raw_data: schemas.PostProcurementCycles,
):
    week_label: str = raw_data.week_label
    is_open: Union[int, float] = raw_data.is_open
    starts_at_dt: str = convert_to_datetime(raw_data.starts_at_dt)
    ends_at_dt: str = convert_to_datetime(raw_data.ends_at_dt)
    closed_at_dt: str = convert_to_datetime(raw_data.closed_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "is_open": is_open,
        "ends_at_dt": ends_at_dt,
        "week_label": week_label,
        "closed_at_dt": closed_at_dt,
        "starts_at_dt": starts_at_dt,
        "created_at_dt": created_at_dt,
    }
    new_procurement_cycles = models.ProcurementCycles(**record_to_be_added)
    db.add(new_procurement_cycles)
    db.commit()
    db.refresh(new_procurement_cycles)
    procurement_cycles_inserted_record = new_procurement_cycles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "procurement_cycles_inserted_record": procurement_cycles_inserted_record
        },
    }
    return res


async def get_catalog_vegetables(
    request: Request,
    db: Session,
):

    query = db.query(models.CatalogVegetables)

    catalog_vegetables_all = query.all()
    catalog_vegetables_all = (
        [new_data.to_dict() for new_data in catalog_vegetables_all]
        if catalog_vegetables_all
        else catalog_vegetables_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"catalog_vegetables_all": catalog_vegetables_all},
    }
    return res


async def put_procurement_cycles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProcurementCyclesId,
):
    id: str = raw_data.id
    week_label: str = raw_data.week_label
    is_open: Union[int, float] = raw_data.is_open
    starts_at_dt: str = convert_to_datetime(raw_data.starts_at_dt)
    ends_at_dt: str = convert_to_datetime(raw_data.ends_at_dt)
    closed_at_dt: str = convert_to_datetime(raw_data.closed_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.ProcurementCycles)
    query = query.filter(and_(models.ProcurementCycles.id == id))
    procurement_cycles_edited_record = query.first()

    if procurement_cycles_edited_record:
        for key, value in {
            "id": id,
            "is_open": is_open,
            "ends_at_dt": ends_at_dt,
            "week_label": week_label,
            "closed_at_dt": closed_at_dt,
            "starts_at_dt": starts_at_dt,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(procurement_cycles_edited_record, key, value)

        db.commit()

        db.refresh(procurement_cycles_edited_record)

        procurement_cycles_edited_record = (
            procurement_cycles_edited_record.to_dict()
            if hasattr(procurement_cycles_edited_record, "to_dict")
            else vars(procurement_cycles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"procurement_cycles_edited_record": procurement_cycles_edited_record},
    }
    return res


async def get_catalog_vegetables_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CatalogVegetables)
    query = query.filter(and_(models.CatalogVegetables.id == id))

    catalog_vegetables_one = query.first()

    catalog_vegetables_one = (
        (
            catalog_vegetables_one.to_dict()
            if hasattr(catalog_vegetables_one, "to_dict")
            else vars(catalog_vegetables_one)
        )
        if catalog_vegetables_one
        else catalog_vegetables_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"catalog_vegetables_one": catalog_vegetables_one},
    }
    return res


async def delete_procurement_cycles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ProcurementCycles)
    query = query.filter(and_(models.ProcurementCycles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        procurement_cycles_deleted = record_to_delete.to_dict()
    else:
        procurement_cycles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"procurement_cycles_deleted": procurement_cycles_deleted},
    }
    return res


async def put_procurement_items_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProcurementItemsId,
):
    id: str = raw_data.id
    cycle_id: Union[int, float] = raw_data.cycle_id
    user_id: Union[int, float] = raw_data.user_id
    vegetable_id: Union[int, float] = raw_data.vegetable_id
    quantity: float = raw_data.quantity
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.ProcurementItems)
    query = query.filter(and_(models.ProcurementItems.id == id))
    procurement_items_edited_record = query.first()

    if procurement_items_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "cycle_id": cycle_id,
            "quantity": quantity,
            "vegetable_id": vegetable_id,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(procurement_items_edited_record, key, value)

        db.commit()

        db.refresh(procurement_items_edited_record)

        procurement_items_edited_record = (
            procurement_items_edited_record.to_dict()
            if hasattr(procurement_items_edited_record, "to_dict")
            else vars(procurement_items_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"procurement_items_edited_record": procurement_items_edited_record},
    }
    return res


async def delete_procurement_items_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ProcurementItems)
    query = query.filter(and_(models.ProcurementItems.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        procurement_items_deleted = record_to_delete.to_dict()
    else:
        procurement_items_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"procurement_items_deleted": procurement_items_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """LcIRy4WPN9LcBmRjbyspF3kuGq495-GOIzpKwAXkxjo="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def post_catalog_vegetables(
    request: Request,
    db: Session,
    raw_data: schemas.PostCatalogVegetables,
):
    name_marathi: str = raw_data.name_marathi
    name_english: str = raw_data.name_english
    unit_type: str = raw_data.unit_type
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "is_active": is_active,
        "unit_type": unit_type,
        "name_english": name_english,
        "name_marathi": name_marathi,
        "created_at_dt": created_at_dt,
    }
    new_catalog_vegetables = models.CatalogVegetables(**record_to_be_added)
    db.add(new_catalog_vegetables)
    db.commit()
    db.refresh(new_catalog_vegetables)
    catalog_vegetables_inserted_record = new_catalog_vegetables.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "catalog_vegetables_inserted_record": catalog_vegetables_inserted_record
        },
    }
    return res


async def put_catalog_vegetables_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCatalogVegetablesId,
):
    id: str = raw_data.id
    name_marathi: str = raw_data.name_marathi
    name_english: str = raw_data.name_english
    unit_type: str = raw_data.unit_type
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.CatalogVegetables)
    query = query.filter(and_(models.CatalogVegetables.id == id))
    catalog_vegetables_edited_record = query.first()

    if catalog_vegetables_edited_record:
        for key, value in {
            "id": id,
            "is_active": is_active,
            "unit_type": unit_type,
            "name_english": name_english,
            "name_marathi": name_marathi,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(catalog_vegetables_edited_record, key, value)

        db.commit()

        db.refresh(catalog_vegetables_edited_record)

        catalog_vegetables_edited_record = (
            catalog_vegetables_edited_record.to_dict()
            if hasattr(catalog_vegetables_edited_record, "to_dict")
            else vars(catalog_vegetables_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"catalog_vegetables_edited_record": catalog_vegetables_edited_record},
    }
    return res


async def delete_catalog_vegetables_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CatalogVegetables)
    query = query.filter(and_(models.CatalogVegetables.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        catalog_vegetables_deleted = record_to_delete.to_dict()
    else:
        catalog_vegetables_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"catalog_vegetables_deleted": catalog_vegetables_deleted},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJ2YWlzaG5hdmkuYnVqYXZlQGdtYWlsLmNvbSIsICJ1c2VyX2lkIjogImM4ODhkYThjYTljYzRiMDU5YmExZjQwOWEwMjJiMTA0IiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMDEiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogImM4ODhkYThjYTljYzRiMDU5YmExZjQwOWEwMjJiMTA0IiwgInNpZ251cF9xdWVzdGlvbiI6IDMsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzgzMzQwODMxLCAiZXhwaXJ5X3RpbWUiOiAxNzgzMzQwODMxfRq_39O-2x_87WQfvva0D5dbjSsmObVIPf8mMJPq8XKNBRP2nU7R9fu212DA-A5A3LZFp5XrFoLFfwt386HusQo",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_8d1739d4b34b4e48b5b5e5ecc5e16764",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """LcIRy4WPN9LcBmRjbyspF3kuGq495-GOIzpKwAXkxjo=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
