from typing import Annotated, Any, Literal
from fastapi import APIRouter, Depends, HTTPException, status, Body, Path, Query, Request, Response
import asyncio
import gzip

from ..database.database import *
from ..core.config import *
from .dependencies import *

router = APIRouter(tags=["git"])

async def verifyGitAccess(
    db : Session,
    service:Literal["git-receive-pack", "git-upload-pack"],
    # type : Literal["info", "pack"],
    project:ProjectRead,
    request:Request
    ):
    """Verifier to make sure that the git user can access the project.\n
    For Public projects allows cloning, pulling, forking even without authorization.
    However for pushing to public projects we verify the user from git request header.\n
    For Private projects, we need the user to be logged in and we verify he has access and can modify the project.
    
    Attributes:
        db : Database session to get user details if required from database
        service : The type of git service git-receive-pack or git-upload-pack to check if its pull or push
        project : The project details to determine if its public or private and get its members
        request : Raw request sent by git

    Returns:
        `None` if the request needs no authorization or User object containing info about the git user

    Raises:
        HTTPException : With 403 FORBIDDEN error if the user is trying to access a project that he has no access to,
            or the user tried to push to a project where their role is only READER
    """


    unauthorizedException = HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Current User does not have access to Project"
    )

    if not project.is_private:
        # Logged in user only for push but allow both logged in and non logged in user for pull
        if service == "git-upload-pack":
            return None
        else:
            #TODO : Allow push(check type is pack) only to non default branch
            currentUser = await getGitUser(db, request)
            return currentUser
    else:
        # Check for login and then check for project access
        currentUser = await getGitUser(db, request)
        hasAccess, userRole = getUserProjectAccess(db, project, currentUser.user_id)

        if not hasAccess:
            raise unauthorizedException

        # Allow pull for everybody who has access
        if service == "git-upload-pack":
            return None

        # Push can only be allowed to TeamRole.LEAD and TeamRole.CONTRIBUTOR
        if userRole==TeamRole.READER:
            raise unauthorizedException

        return currentUser
        
def formatReponse(stdout:bytes):
    """Parse the raw response sent by git-http.\n
    Parses the reponse, creates the header dictionary and returns it along with the content
    
    Attributes:
        stdout: Raw output from git-http

    Returns:
        A tuple with the header dict and the raw body
    """

    # Git adds the headers at top and seperates the content by "\r\n\r\n" so we split it there
    rawHeaders, rawBody = stdout.split(b"\r\n\r\n", 1)
    headerStr = rawHeaders.decode()

    # Reponse header
    headersDict = {}
    for line in headerStr.splitlines():
        key, value = line.split(":",1 )
        headersDict[key.strip()] = value.strip()

    return headersDict, rawBody


@router.get("/repos/{projectSlug}.git/info/refs")
async def gitInfo(
    request:Request, 
    service:Annotated[Literal["git-receive-pack", "git-upload-pack"], Query()], 
    project:ProjectDependence,
    db:DatabaseDependence):
    """Endpoint to manage git info requests
    
    Attributes:
        request : The raw request sent by git
        service : The type of query, used to determine if for push or pull
        project : Injected Project details determined from project slug
        db : Injected Database session

    Returns:
        Reponse containg the header and body of response from git-http
    """

    currentUser : User|None = await verifyGitAccess(db, service, project, request)

    env = {
        "GIT_PROJECT_ROOT": str(BASE_PROJECTS_FOLDER.absolute().resolve()),
        "GIT_HTTP_EXPORT_ALL" : "1",
        "PATH_INFO" : f"/{project.slug}.git/info/refs",
        "REQUEST_METHOD" : "GET",
        "QUERY_STRING" : request.url.query,
        "CONTENT_TYPE" : request.headers.get("content-type",""),
    }
    if service=="git-receive-pack" and currentUser:
        env["REMOTE_USER"] = currentUser.username
        env["REMOTE_ADDR"] = request.client.host if request.client else "127.0.0.1"
        env["GIT_COMMITTER_NAME"] = currentUser.username
        env["GIT_COMMITTER_EMAIL"] = currentUser.email

    proc = await asyncio.create_subprocess_exec(
        "git", "http-backend",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env
    )

    stdout, stderr = await proc.communicate()

    headersDict, rawBody = formatReponse(stdout)

    return Response(content=rawBody, headers=headersDict)


@router.post("/repos/{projectSlug}.git/git-upload-pack")
async def gitUploadPack(
    request:Request, 
    project:ProjectDependence,
    db:DatabaseDependence):
    """Endpoint to manage git pull and clone requests
    
    Attributes:
        request : The raw request sent by git
        project : Injected Project details determined from project slug
        db : Injected Database session

    Returns:
        Reponse containg the header and body of response from git-http
    """


    service = "git-upload-pack" # We set the service here since we know it 

    currentUser : User|None = await verifyGitAccess(db, service, project, request)

    env = {
        "GIT_PROJECT_ROOT": str(BASE_PROJECTS_FOLDER.absolute().resolve()),
        "GIT_HTTP_EXPORT_ALL" : "1",
        "PATH_INFO" : f"/{project.slug}.git/{service}",
        "REQUEST_METHOD" : "POST",
        "QUERY_STRING" : request.url.query,
        "CONTENT_TYPE" : request.headers.get("content-type",""),
    }

    proc = await asyncio.create_subprocess_exec(
        "git", "http-backend",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env
    )

    reqBody = await request.body() # get the raw request body sent by git
    stdout, stderr = await proc.communicate(input=reqBody)

    headersDict, rawBody = formatReponse(stdout)

    return Response(content=rawBody, headers=headersDict)

@router.post("/repos/{projectSlug}.git/git-receive-pack")
async def gitReceivePack(
    request:Request, 
    project:ProjectDependence,
    db:DatabaseDependence):
    """Endpoint to manage git push requests
        
    Attributes:
        request : The raw request sent by git
        project : Injected Project details determined from project slug
        db : Injected Database session

    Returns:
        Reponse containg the header and body of response from git-http
    """

    service = "git-receive-pack" # We set the service here since we know it

    currentUser : User|None = await verifyGitAccess(db, service, project, request)

    if not currentUser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current User does not have access to Project"
        )

    # Decompress if Git CLI gzipped the packfile request
    reqBody = await request.body() # get the raw request body sent by git
    if request.headers.get("content-encoding") == "gzip":
        reqBody = gzip.decompress(reqBody)

    env = {
        "GIT_PROJECT_ROOT": str(BASE_PROJECTS_FOLDER.absolute().resolve()),
        "GIT_HTTP_EXPORT_ALL" : "1",
        "PATH_INFO" : f"/{project.slug}.git/{service}",
        "REQUEST_METHOD" : "POST",
        "QUERY_STRING" : request.url.query,
        "CONTENT_TYPE" : request.headers.get("content-type",""),
        "REMOTE_USER" : currentUser.username,
        "REMOTE_ADDR" : request.client.host if request.client else "127.0.0.1",
        "GIT_COMMITTER_NAME" : currentUser.username,
        "GIT_COMMITTER_EMAIL" : currentUser.email,
    }

    proc = await asyncio.create_subprocess_exec(
        "git", "http-backend",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env
    )

    stdout, stderr = await proc.communicate(input=reqBody)

    headersDict, rawBody = formatReponse(stdout)

    return Response(content=rawBody, headers=headersDict)