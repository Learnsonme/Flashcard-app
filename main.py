from fastapi import FastAPI
from models import Subject, engine, Card, Topic, User, Progress, Base
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
from pydantic import BaseModel
from passlib.context import CryptContext
from fastapi.responses import FileResponse
from jose import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.mount("/media", StaticFiles(directory="media"), name="media")

Base.metadata.create_all(engine)

def ensure_progress_columns():
    with engine.connect() as conn:
        result = conn.execute(text("PRAGMA table_info(progress)"))
        column_names = [row[1] for row in result.fetchall()]
        if "is_correct" not in column_names:
            conn.execute(text("ALTER TABLE progress ADD COLUMN is_correct BOOLEAN DEFAULT 0"))

ensure_progress_columns()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()
load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY")
Algorithm = "HS256"

class SignupRequest(BaseModel):
    email: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

class ProgressRequest(BaseModel):
    card_id: int
    correct: bool

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
Session = sessionmaker(bind=engine)


@app.get("/")
def read_root():
    return FileResponse("app.html")


@app.get("/subjects")
def get_subjects():
    session = Session()
    subjects = session.query(Subject).all()
    result = []
    for subject in subjects:
        result.append({"id": subject.id, "name": subject.name, "exam_board": subject.exam_board})
    session.close()
    return result


@app.post("/cards/{subject_id}")
def get_cards(subject_id: int, credentials: HTTPAuthorizationCredentials = Depends(security)):
    session = Session()
    token = credentials.credentials
    decoded = jwt.decode(token, SECRET_KEY, algorithms=[Algorithm])
    user_id = decoded["user_id"]
    user = session.query(User).filter_by(id=user_id).first()
    currentIndex = session.query(Card).join(Topic).join(Progress).filter(
        Topic.subject_id == subject_id
    ).filter(Progress.user_id == user_id).count()
    cards = session.query(Card).join(Topic).filter(Topic.subject_id == subject_id).all()
    cards_list = []
    for card in cards:
        cards_list.append({"id": card.id, "Question": card.question, "Answer": card.answer})
    session.close()
    if not user.is_paid:
        cards_list = cards_list[:10]
    return {"cards_list": cards_list, "currentIndex": currentIndex, "is_paid": user.is_paid}


@app.post("/signup")
def signup(request: SignupRequest):
    if len(request.password.encode("utf-8")) > 72:
        return {"message": "Password is too long (max 72 characters)"}
    session = Session()
    hashed_password = pwd_context.hash(request.password)
    session.add(User(email=request.email, password_hash=hashed_password))
    session.commit()
    return {"message": "User created!"}


@app.post("/login")
# test email: test@gmail.com password:testme1234
def login(request: LoginRequest):
    session = Session()
    email_verify = session.query(User).filter_by(email=request.email).first()
    if email_verify == None:
        return {"message": "Email not found"}
    password_check = pwd_context.verify(request.password, email_verify.password_hash)
    if password_check:
        login_token = jwt.encode({"user_id": email_verify.id}, key=SECRET_KEY, algorithm=Algorithm)
        return {"message": "Successful login", "token": login_token}
    else:
        return {"message": "Invalid password"}


@app.post("/progress")
def progress_tracking(request: ProgressRequest, credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    decoded = jwt.decode(token, SECRET_KEY, algorithms=[Algorithm])
    user_id = decoded["user_id"]
    session = Session()
    card_exist = session.query(Progress).filter_by(card_id=request.card_id, user_id=user_id).first()
    if card_exist == None:
        if request.correct:
            session.add(Progress(user_id=user_id, card_id=request.card_id, times_seen=1, times_correct=1, is_correct=True))
        else:
            session.add(Progress(user_id=user_id, card_id=request.card_id, times_seen=1, times_correct=0, is_correct=False))
    else:
        card_exist.times_seen += 1
        if request.correct:
            card_exist.times_correct += 1
            card_exist.is_correct = True
        else:
            card_exist.is_correct = False
        session.add(card_exist)
    session.commit()
    session.close()
    return {"message": "Progress updated!"}


@app.get("/dashboard")
def subject_completion(credentials: HTTPAuthorizationCredentials = Depends(security)):
    progress_report = []
    token = credentials.credentials
    decoded = jwt.decode(token, SECRET_KEY, algorithms=[Algorithm])
    user_id = decoded["user_id"]
    session = Session()
    subjects = session.query(Subject).all()
    for subject in subjects:
        total_cards = session.query(Card).join(Topic).filter(Topic.subject_id == subject.id).count()
        total_completed_cards = session.query(Progress).join(Card).join(Topic).filter(
            Topic.subject_id == subject.id,
            Progress.user_id == user_id
        ).count()
        total_mistakes = session.query(Progress).join(Card).join(Topic).filter(
            Topic.subject_id == subject.id,
            Progress.user_id == user_id,
            Progress.is_correct == False
        ).count()
        progress_report.append({
            "id": subject.id,
            "subject": subject.name,
            "seen": total_completed_cards,
            "total": total_cards,
            "mistakes": total_mistakes
        })
    user = session.query(User).filter(User.id == user_id).first()
    session.close()
    return {"email": user.email, "progress": progress_report}


@app.get("/redo/{subject_id}")
def get_redo_cards(subject_id: int, credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    decoded = jwt.decode(token, SECRET_KEY, algorithms=[Algorithm])
    user_id = decoded["user_id"]
    session = Session()
    wrong_cards = session.query(Card).join(Topic).join(Progress, Progress.card_id == Card.id).filter(
        Topic.subject_id == subject_id,
        Progress.user_id == user_id,
        Progress.is_correct == False
    ).all()
    cards_list = [{"id": card.id, "Question": card.question, "Answer": card.answer} for card in wrong_cards]
    session.close()
    return {"cards_list": cards_list}


@app.post("/restart/{subject_id}")
def reshuffle_cards(subject_id: int, credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    decoded = jwt.decode(token, SECRET_KEY, algorithms=[Algorithm])
    user_id = decoded["user_id"]
    session = Session()
    card_ids = session.query(Card.id).join(Topic).filter(Topic.subject_id == subject_id)
    cards_id = [c[0] for c in card_ids]
    session.query(Progress).filter(
        Progress.card_id.in_(cards_id),
        Progress.user_id == user_id
    ).delete(synchronize_session=False)
    session.commit()
    session.close()
    return {"message": "Deck restarted!"}


@app.post("/upgrade")
def user_upgrade(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    decoded = jwt.decode(token, SECRET_KEY, algorithms=[Algorithm])
    user_id = decoded["user_id"]
    session = Session()
    user = session.query(User).filter(User.id == user_id).first()
    user.is_paid = True
    session.add(user)
    session.commit()
    session.close()
    return {"message": "You're now a paid member!"}