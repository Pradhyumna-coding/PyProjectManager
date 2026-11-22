from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, status, Body

from ..database.database import *
from ..datamodels.team import Team_Create,Team_Members_Add,Team_Info,Team_Members_Info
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
    test3 = getUserById(member.user_id,db)
    if test3 is None:
        raise HTTPException(status_code = 404,detail = "User does not exist")

    """ test4 checks if user_id is already present in that team"""
    test4 = db.query(Team_MembersDb).filter(Team_MembersDb.team_id == team_id,Team_MembersDb.user_id == member.user_id).first()
    if test4 is not None:
        raise HTTPException(status_code= 409,detail = "User already exists in the team")
    


    """ all checks done now to add the team_member into the database we call a function """

    new_member = addMember(db, team_id, member, current_user)
    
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
@router.get("/teams/team_members/{team_id}",response_model = list[Team_Members_Info],status_code= 200,description = "Success")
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
def patch_team(team_id : str,team: Team_Info,current_user : CurrentActiveUserDependence,db:DatabaseDependence):
    """ first checks if he is the team lead """
    test = check_team_lead(db, team_id, current_user)
    if not test:
        raise HTTPException(status_code=403,detail="access denied")

    """ now sends request the function """
    updated_team = patchTeam(db,team_id,team, current_user)
    if updated_team is None:
        raise HTTPException(
            status_code=404,
            detail="Team does not exist"
        )
    return updated_team

""" to change team_member related info """
@router.patch("/teams/{team_id}/members/{user_id}",status_code= 200,response_model=Team_Members_Info,description="Success")
def patch_team_member(member : Team_Members_Info,team_id : str,user_id: str,
                      db:DatabaseDependence, current_user:CurrentActiveUserDependence):
    
    """ first checks if he is the team lead"""
    test = check_team_lead(db, team_id, current_user)
    if not test:
        raise HTTPException(status_code=403,detail="access denied")
    """ now sends request to the function"""
    updated_member = patchTeamMember(db, team_id,member)
    if updated_member is None:
        raise HTTPException(
            status_code=404,
            detail="Member does not exist"
        )
    return updated_member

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
@router.delete("/teams/{team_id}/{user_id}",status_code= 200,description="Success")
def delete_team_member(team_id : str,user_id : str,db : DatabaseDependence,current_user : CurrentActiveUserDependence):
    """ checks if user exist in the team"""
    member = db.query(Team_MembersDb).filter(Team_MembersDb.team_id == team_id,Team_MembersDb.user_id == user_id).first()
    team = db.query(TeamDb).filter(TeamDb.team_id == team_id).first()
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

