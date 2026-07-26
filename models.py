from sqlalchemy import Column, Integer, String, ForeignKey, Text, DateTime, Boolean, Float
from sqlalchemy.orm import declarative_base
import datetime
from sqlalchemy import create_engine
Base = declarative_base()

class Subject(Base):
    __tablename__ = "subjects"
    id = Column(Integer, primary_key = True)
    name = Column(String)
    exam_board = Column(String)

class Topic(Base):
    __tablename__ = "topics"
    id = Column(Integer,primary_key=True)
    name = Column(String)
    subject_id = Column(Integer, ForeignKey("subjects.id"))

class Card(Base):
    __tablename__ = "cards"
    id = Column(Integer,primary_key=True)
    question = Column(Text)
    answer = Column(Text)
    topic_id = Column(Integer, ForeignKey("topics.id"))

class User(Base):
    __tablename__ = "users"
    id = Column(Integer,primary_key=True)
    email = Column(String)
    password_hash = Column(String)
    is_paid = Column(Boolean, default=False)

class Progress(Base):
    __tablename__ = "progress"
    id = Column(Integer,primary_key = True)
    user_id = Column(Integer,ForeignKey("users.id"))
    card_id = Column(Integer,ForeignKey("cards.id"))
    times_seen = Column(Integer, default=0)
    times_correct = Column(Integer, default=0)
    is_correct = Column(Boolean, default=False)
    next_review_date = Column(DateTime)
    ease_factor = Column(Float, default=2.5)
    interval = Column(Integer, default=0)
    repetition = Column(Integer, default=0)

engine = create_engine("sqlite:///flashcards.db")

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    print("Database is ready!")