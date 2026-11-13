from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, status

from ..database.database import getDb
from ..datamodels.team import Team_Create,Team_Members
from ..database.dataschemas.team import Team as TeamDb
from ..core.security import createUUID
from ..datamodels.user import UserInternal
from .dependencies import getCurrentActiveUser

router = APIRouter(tags=["teams"])

""" creating team by giving some team_info """

@router.post("/teams/",status_code=201,description="team successfully created")
def create_team(body : Team_Create,db : Session = Depends(getDb),current_user:UserInternal = Depends(getCurrentActiveUser)):
    team_data = body.model_dump
    new_team = TeamDb(**team_data,team_lead_id = current_user.user_id)
    db.add(new_team)
    db.commit()
    db.refresh(new_team)
    return new_team


""" adding team members into the team"""

@router.post("/teams/{team_id}/members/add",status_code = 201,description="successfully added")
def add_team_member(body : Team_Members,db = Session = Depends(getDb)):
    


