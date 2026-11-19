class ProjectCreate(BaseModel):

    name: str
    description: str = ""
    owner: str


class ProjectUpdate(BaseModel):

    name: str | None = None
    description: str | None = None