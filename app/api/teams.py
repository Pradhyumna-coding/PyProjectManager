from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, status

from ..database.database import getDb
from ..datamodels.team import Team_Create,Team_Members,Team_Info,Team_Members_Info
from ..database.dataschemas.team import Team as TeamDb
from ..database.dataschemas.user import User as UserDb
from ..database.dataschemas.team import Team_Members as Team_MembersDb
from ..core.security import createUUID
from ..datamodels.user import UserInternal
from .dependencies import getCurrentActiveUser

router = APIRouter(tags=["teams"])

""" creating team by giving some team_info and returns response in team_info model """
@router.post("/teams/",response_model=Team_Info,status_code=201,description="team successfully created")
def create_team(body: Team_Create,db : Session = Depends(getDb),current_user:UserInternal = Depends(getCurrentActiveUser)):
    team_data = body.model_dump()
    new_team = TeamDb(**team_data,team_lead_id = current_user.user_id)
    db.add(new_team)
    db.commit()
    db.refresh(new_team)
    return new_team


""" adding team members into the team and returns response in team_members_info"""
@router.post("/teams/{team_id}/members/add",response_model=Team_Members_Info,status_code = 201,description="successfully added")
def add_team_member(team_id : str,member : Team_Members,db : Session = Depends(getDb),current_user :UserInternal = Depends(getCurrentActiveUser)):
    
    """ test1 checks if team_id exists"""
    test1 = team_id in db.get(TeamDb,team_id)
    if test1 is None:
        raise HTTPException(status_code = 404,detail = "team_id is not present")
    
    """ test2 checks if user_id exists"""
    test2 = member.user_id in db.get(UserDb,member.user_id)
    if test2 is None:
        raise HTTPException(status_code = 404,detail = "User does not exist")

    """ test3 checks if user_id is already present in that team"""
    test3 = member.user_id in db.query(Team_MembersDb).filter(Team_MembersDb.team_id == team_id,Team_MembersDb.user_id == member.user_id).first()
    if test3 is None:
        raise HTTPException(status_code= 409,detail = "User already exists in the team")

    """ test4 if role of current user is a admin"""
    


    """ all checks done now we add the team_member into the database"""
    member_data = member.model_dump()
    new_member = Team_MembersDb(**member_data,team_id = team_id)
    db.add(new_member)
    db.commit()
    db.refresh(new_member)
    return new_member


""" gets back information using team_id"""
@router.get("/teams/{team_id}",response_model=Team_Info,status_code= 200,description="found the team")
def get_team(team_id : str,db : Session = Depends(getDb)):
    team = db.get(TeamDb,team_id)
    return team


""" gets back information about team_members using team_id"""
@router.get("/teams/team_members/{team_id}",status_code= 200,description = " success")
def get_team_members(team_id : str,db : Session = Depends(getDb)):
    team_members = db.query(Team_Members).filter(Team_Members.team_id == team_id).all()
    return team_members

""" gets backs information about user using team_id and user_id"""
@router.get("/teams/{team_id}/{user_id}",status_code= 200,description= "Success")
def get_team_user_info(team_id : str,user_id : str,db : Session = Depends(getDb)):
    member_info = db.query(Team_MembersDb).filter(Team_MembersDb.team_id == team_id,Team_MembersDb.user_id == user_id).first()
    return member_info

""" deleting team using team_id """
@router.delete("/teams/{team_id}",status_code= 200,description="Success")
def delete_team(team_id : str,db : Session = Depends(getDb)):
