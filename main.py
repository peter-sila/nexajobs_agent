
import os
import re
import secrets
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

app = FastAPI(
    title="NexaJob Agent API",
    description="Python service for analyzing job listings",
    version="2.0.0"
)

bearer_scheme = HTTPBearer(auto_error=False)
API_ACCESS_TOKEN = os.environ["API_ACCESS_TOKEN"]


def require_access_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not secrets.compare_digest(credentials.credentials, API_ACCESS_TOKEN)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing access token",
            headers={"WWW-Authenticate": "Bearer"},
        )


class Job(BaseModel):
    company: str = ""
    position: str = ""
    location: str = ""
    job_type: str = ""
    experience_required: str = ""
    description: str = ""
    url: str = ""
    job_id: str = ""


@app.get("/")
def home():
    return {
        "message": "NexaJob Agent Python API is running!"
    }


def calculate_role_score(position):

    title = position.lower()

    role_keywords = [
        "ai engineer",
        "artificial intelligence",
        "software engineer",
        "software developer",
        "full-stack",
        "full stack",
        "frontend developer",
        "backend",
        "back-end",
        "soc analyst",
        "security analyst",
        "cybersecurity",
        "security operations",
        "ict support",
        "it support",
        "technical support",
        "service desk",
        "help desk",
        "system administrator",
        "network engineer"
    ]

    if any(keyword in title for keyword in role_keywords):
        return 40

    return 0


def calculate_location_score(location, description):

    location = location.lower()
    description = description.lower()

    # Explicit location restrictions take priority
    restricted_phrases = [
        "must reside in the united states",
        "must be based in the united states",
        "us residents only",
        "usa residents only",
        "must reside in the us",
        "canada residents only"
    ]

    if any(phrase in description for phrase in restricted_phrases):
        return 0

    if any(word in location for word in [
        "kenya", "nairobi", "kiambu",
        "worldwide", "africa", "global", "anywhere"
    ]):
        return 25

    if "remote" in location:
        return 15

    return 0


def calculate_experience_score(experience, description, position):

    text = (
        experience + " " +
        description + " " +
        position
    ).lower()

    if any(word in text for word in [
        "internship", "entry level", "entry-level",
        "no experience required", "graduate"
    ]):
        return 20

    years = re.findall(r"(\d+)\+?\s*years?", text)

    if years:
        required_years = max(int(year) for year in years)

        if required_years <= 2:
            return 15
        elif required_years <= 4:
            return 8
        else:
            return 3

    return 10


def calculate_job_type_score(job_type):

    job_type = job_type.lower().replace("-", "_").replace(" ", "_")

    accepted_types = [
        "full_time",
        "part_time",
        "internship",
        "contract"
    ]

    if job_type in accepted_types:
        return 15

    if job_type == "freelance":
        return 10

    return 0


@app.post("/analyze-job", dependencies=[Depends(require_access_token)])
def analyze_job(job: Job):

    role_score = calculate_role_score(job.position)

    location_score = calculate_location_score(
        job.location,
        job.description
    )

    experience_score = calculate_experience_score(
        job.experience_required,
        job.description,
        job.position
    )

    job_type_score = calculate_job_type_score(job.job_type)

    final_score = (
        role_score +
        location_score +
        experience_score +
        job_type_score
    )

    if final_score >= 70:
        recommendation = "Good Match"
    elif final_score >= 40:
        recommendation = "Needs Review"
    else:
        recommendation = "Low Match"

    return {
        "job_id": job.job_id,
        "company": job.company,
        "position": job.position,
        "match_score": final_score,
        "recommendation": recommendation,
        "score_breakdown": {
            "role_score": role_score,
            "location_score": location_score,
            "experience_score": experience_score,
            "job_type_score": job_type_score
        }
    }
