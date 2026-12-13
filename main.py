from fastapi import FastAPI
from models import Subject, engine, Card, Topic, User, Progress, Base
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
from pydantic import BaseModel
from fastapi.responses import FileResponse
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

class ProgressRequest(BaseModel):
    card_id: int
    correct: bool

Session = sessionmaker(bind=engine)

GUEST_EMAIL = "guest"


def get_guest_user_id():
    """There is no login, so everyone uses one built-in guest user for progress."""
    session = Session()
    user = session.query(User).filter_by(email=GUEST_EMAIL).first()
    if user is None:
        user = User(email=GUEST_EMAIL, password_hash="")
        session.add(user)
        session.commit()
    user_id = user.id
    session.close()
    return user_id


@app.get("/")
def read_root():
    return FileResponse("index.html")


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
def get_cards(subject_id: int):
    session = Session()
    user_id = get_guest_user_id()
    currentIndex = session.query(Card).join(Topic).join(Progress).filter(
        Topic.subject_id == subject_id
    ).filter(Progress.user_id == user_id).count()
    cards = session.query(Card).join(Topic).filter(Topic.subject_id == subject_id).all()
    cards_list = []
    for card in cards:
        cards_list.append({"id": card.id, "Question": card.question, "Answer": card.answer})
    session.close()
    return {"cards_list": cards_list, "currentIndex": currentIndex}


@app.post("/progress")
def progress_tracking(request: ProgressRequest):
    user_id = get_guest_user_id()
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
def subject_completion():
    progress_report = []
    user_id = get_guest_user_id()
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
    session.close()
    return {"progress": progress_report}


@app.get("/redo/{subject_id}")
def get_redo_cards(subject_id: int):
    user_id = get_guest_user_id()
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
def reshuffle_cards(subject_id: int):
    user_id = get_guest_user_id()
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

