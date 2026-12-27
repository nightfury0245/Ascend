from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import Auth, current_auth, full_player, onboarded_player
from app.api.schemas import (BlockIn, BlockPatch, CapacityIn, DeleteAccount, NorthStarIn, OnboardingIn, PasswordChange,
                             ProfilePatch)
from app.db.models import AuthSession, Player
from app.db.session import get_db
from app.services import auth as auth_svc
from app.services import players as svc
from app.services.common import parse_uuid

router = APIRouter(tags=["player"])


def _me(p: Player) -> dict:
    return {"id": str(p.id), "email": p.email, "display_name": p.display_name, "timezone": p.timezone, "title": p.title,
            "onboarded": p.onboarding_completed_at is not None, "planner_uses_profile": p.planner_uses_profile,
            "planning_notice_pending": p.planning_notice_seen_at is None,
            "shape_quests": p.shape_quests, "quiet_lines": p.quiet_lines, "mind_ai": p.mind_ai}


@router.get("/me")
def me(player: Player = Depends(full_player)):
    return _me(player)


@router.patch("/me")
def patch_me(body: ProfilePatch, player: Player = Depends(full_player), db: Session = Depends(get_db, scope="function")):
    svc.update_profile(db, player, body.display_name, body.timezone, body.title,
                       planner_uses_profile=body.planner_uses_profile, notice_seen=bool(body.planning_notice_seen),
                       shape_quests=body.shape_quests, quiet_lines=body.quiet_lines, mind_ai=body.mind_ai)
    return _me(player)


@router.post("/me/password", status_code=204)
def change_password(body: PasswordChange, auth: Auth = Depends(current_auth), player: Player = Depends(full_player),
                    db: Session = Depends(get_db, scope="function")):
    auth_svc.change_password(db, player, body.current_password, body.new_password, keep_session=auth.session_id)
    return Response(status_code=204)


@router.get("/me/export")
def export(player: Player = Depends(full_player), db: Session = Depends(get_db, scope="function")):
    return svc.export(db, player)


@router.delete("/me", status_code=204)
def delete_me(body: DeleteAccount, player: Player = Depends(full_player), db: Session = Depends(get_db, scope="function")):
    svc.delete_account(db, player, body.password)
    return Response(status_code=204)


@router.get("/onboarding/catalogue")
def onboarding_catalogue():
    return svc.catalogue()


@router.post("/onboarding/complete", status_code=201)
def onboarding_complete(body: OnboardingIn, player: Player = Depends(full_player), db: Session = Depends(get_db, scope="function")):
    svc.complete_onboarding(db, player, body.model_dump())
    return _me(player)


@router.get("/north-star")
def north_star(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return svc.get_north_star(db, player)


@router.put("/north-star")
def put_north_star(body: NorthStarIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return svc.put_north_star(db, player, body.statement, body.values, body.aspiration)


@router.post("/north-star/later", status_code=204)
def north_star_later(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    svc.north_star_later(db, player)
    return Response(status_code=204)


@router.get("/capacity")
def capacity(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return svc.get_capacity(db, player)


@router.put("/capacity")
def put_capacity(body: CapacityIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return svc.put_capacity(db, player, body.model_dump())


@router.get("/protected-blocks")
def blocks(player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return svc.list_blocks(db, player)


@router.post("/protected-blocks", status_code=201)
def add_block(body: BlockIn, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return svc.add_block(db, player, body.model_dump())


@router.patch("/protected-blocks/{block_id}")
def patch_block(block_id: str, body: BlockPatch, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    return svc.update_block(db, player, parse_uuid(block_id, "Protected block"), body.model_dump())


@router.delete("/protected-blocks/{block_id}", status_code=204)
def delete_block(block_id: str, player: Player = Depends(onboarded_player), db: Session = Depends(get_db, scope="function")):
    svc.delete_block(db, player, parse_uuid(block_id, "Protected block"))
    return Response(status_code=204)


@router.get("/devices")
def devices(auth: Auth = Depends(current_auth), player: Player = Depends(full_player), db: Session = Depends(get_db, scope="function")):
    current = db.get(AuthSession, auth.session_id)
    return [{"id": str(d.id), "kind": d.kind, "name": d.name, "scope": d.scope,
             "last_seen_at": d.last_seen_at.isoformat() if d.last_seen_at else None,
             "current": current is not None and current.device_id == d.id} for d in auth_svc.list_devices(db, player.id)]


@router.delete("/devices/{device_id}", status_code=204)
def revoke_device(device_id: str, player: Player = Depends(full_player), db: Session = Depends(get_db, scope="function")):
    auth_svc.revoke_device(db, player.id, parse_uuid(device_id, "Device"))
    return Response(status_code=204)
