from sqlalchemy import Column, Integer, String, ForeignKey, Text, DateTime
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

class Progress(Base):
    __tablename__ = "progress"
    id = Column(Integer,primary_key = True)
    user_id = Column(Integer,ForeignKey("users.id"))
    card_id = Column(Integer,ForeignKey("cards.id"))
    times_seen = Column(Integer)
    times_correct = Column(Integer)
    next_review_date = Column(DateTime)

engine = create_engine("sqlite:///flashcards.db")

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    print("Database is ready!")