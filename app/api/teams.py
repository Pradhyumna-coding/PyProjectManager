from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, status, Body
from typing import Annotated

from ..database.database import *
from ..datamodels.team import Team_Create,Team_Members_Add,Team_Info,Team_Members_Info,Team_Member_Update,Team_Update
from ..database.dataschemas.team import Team as TeamDb
from ..database.dataschemas.user import User as UserDb
from ..database.dataschemas.team import Team_Member as Team_MembersDb
from ..core.security import createUUID
from ..datamodels.user import UserInternal
from .dependencies import *

router = APIRouter(tags=["teams"])


##################################
# Post
##################################

""" creating team by giving some team_info and returns response in team_info model """
@router.post("/teams/",response_model=Team_Info,status_code=201,description="team successfully created")
def create_team(db:DatabaseDependence,
                body: Annotated[Team_Create, Body()], current_user:CurrentActiveUserDependence):
    new_team = createTeam(db, body, current_user)

    leadMember = Team_Members_Add.model_validate(
        {
        "user_id" : current_user.user_id,
        "role" : TeamRole.LEAD,
    }
    )
    addMember(db, new_team.team_id, leadMember)
    return new_team


""" adding team members into the team and returns response in team_members_info"""
@router.post("/teams/{team_id}/members/add",response_model=Team_Members_Info,status_code = 201,description="successfully added")
def add_team_member(team_id : str,member : Team_Members_Add,db : DatabaseDependence,current_user :CurrentActiveUserDependence):

    # TESTS
    """  test1 checks if current user is lead of the given team_id otherwise give access not granted """
    test1 = db.get(TeamDb,team_id)
    if test1 is None:
        raise HTTPException(status_code = 404,detail ="Team does not exist")
    test1 = test1.team_lead_id
    if(test1 != current_user.user_id):
        raise HTTPException(status_code= 403,detail = "access denied")
    
    """ test3 checks if user_id exists"""
    test3 = db.query(UserDb).filter(member.user_id == UserDb.user_id).first()
    if test3 is None:
        raise HTTPException(status_code = 404,detail = "User does not exist")

    """ test4 checks if user_id is already present in that team"""
    test4 = db.query(Team_MembersDb).filter(Team_MembersDb.team_id == team_id,Team_MembersDb.user_id == member.user_id).first()
    if test4 is not None:
        raise HTTPException(status_code= 409,detail = "User already exists in the team")
    


    """ all checks done now to add the team_member into the database we call a function """

    new_member = addMember(db, team_id, member)
    
    return new_member

##################################
# Get
##################################

""" gets back information using team_id """
@router.get("/teams/{team_id}",response_model=Team_Info,status_code= 200,description="found the team")
def get_team(team_id : str,db : DatabaseDependence):
    team = getTeamById(db,team_id)
    if team is None:
        raise HTTPException(
        status_code=404,
        detail="Team does not exist"
    )
    teamPy = Team_Info.model_validate(team)
    return teamPy


""" gets back information about team_members using team_id"""
@router.get("/teams/{team_id}/members",response_model = list[Team_Members_Info],status_code= 200,description = "Success")
def get_team_members(team_id : str,db : DatabaseDependence):
    test = getTeamById(db,team_id)
    if test is None:
        raise HTTPException(status_code = 404,detail = "team does not exist")
    team_members = db.query(Team_MembersDb).filter(Team_MembersDb.team_id == team_id).all()
    return team_members


""" gets backs information about user using team_id and user_id"""
@router.get("/teams/{team_id}/members/{user_id}",status_code= 200,response_model = Team_Members_Info,description= "Success")
def get_team_user_info(team_id : str,user_id : str,db : DatabaseDependence):

    member_info = db.query(Team_MembersDb).filter(Team_MembersDb.team_id == team_id,Team_MembersDb.user_id == user_id).first()
    if member_info is None:
        raise HTTPException(
            status_code=404,
            detail="User is not a member of this team"
        )
    return member_info

##################################
# Patch
##################################

""" to change partial information related to team """
@router.patch("/teams/{team_id}",status_code=200,response_model=Team_Info,description="Success")
def patchTeam(db: DatabaseDependence, team_id: str, team: Team_Update, currentUser:CurrentActiveUserDependence):
    """Updates team information for members of the team."""

    existingTeam = db.get(TeamDb, team_id)
    if existingTeam is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team was not found"
        )

    if getTeamRole(db, team_id, currentUser.user_id) is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    updateValues = team.model_dump(exclude_unset=True)

    try:
        stmt = (
            update(TeamDb)
            .where(TeamDb.team_id == team_id)
            .values(**updateValues)
            .returning(TeamDb)
        )

        updatedTeam = db.scalar(stmt)

        db.commit()
        return updatedTeam

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Team update violates a database constraint"
        )

""" to change team_member related info """
@router.patch("/teams/{team_id}/members/{user_id}",status_code=200,response_model=Team_Members_Info,description="Success")
def patchTeamMember(db: DatabaseDependence,team_id: str,user_id: str,member: Team_Member_Update,current_user:CurrentActiveUserDependence):
    """Updates the role of a team member."""
    
    """ Checks if he has access"""
    team = db.query(TeamDb).filter(TeamDb.team_id == team_id).first()
    updateValues = member.model_dump(exclude_unset=True)
    if team.team_lead_id != current_user.user_id:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )
    try:
        stmt = (
            update(Team_MembersDb)
            .where(
                Team_MembersDb.team_id == team_id,
                Team_MembersDb.user_id == user_id
            )
            .values(**updateValues)
            .returning(Team_MembersDb)
        )

        updatedMember = db.scalar(stmt)

        if updatedMember is None:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Team Member was not found"
            )

        db.commit()
        return updatedMember

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Member update violates a database constraint"
        )

##################################
# Delete
##################################

""" deleting team using team_id """
@router.delete("/teams/{team_id}",status_code= 200,description="Success")
def delete_team(team_id : str,db : DatabaseDependence,current_user:CurrentActiveUserDependence):
    team = db.query(TeamDb).filter(TeamDb.team_id == team_id).first()
    
    """ Checks if team exists """
    if team is None:
        raise HTTPException(status_code= 404,detail= " Team with given team_id is not present")
    if team.team_lead_id != current_user.user_id:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )
    """ Otherwise delete it"""
    db.delete(team)
    db.commit()
    return

"""deleting a team_member using team_id and user_id """
@router.delete("/teams/{team_id}/members/{user_id}",status_code= 200,description="Success")
def delete_team_member(team_id : str,user_id : str,db : DatabaseDependence,current_user : CurrentActiveUserDependence):
    """ checks if user exist in the team"""
    member = db.query(Team_MembersDb).filter(Team_MembersDb.team_id == team_id,Team_MembersDb.user_id == user_id).first()
    team = db.query(TeamDb).filter(TeamDb.team_id == team_id).first()
    if team is None:
        raise HTTPException(status_code=404, detail="Team does not exist")
    if member is None :
        raise HTTPException(status_code = 404,detail="User with the id is not present in the team")
    if team.team_lead_id != current_user.user_id:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )
    db.delete(member)
    db.commit()
    return

