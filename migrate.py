from models import Subject, Topic, Card, engine
from sqlalchemy.orm import sessionmaker
import csv

Session = sessionmaker(bind=engine)
session = Session()

subjects_data = ["Maths","Biology","Chemistry","Physics","English"]


for name in subjects_data:
    existing = session.query(Subject).filter_by(name=name).first()
    if existing:
        continue
    subject = Subject(name=name, exam_board="Edexcel IGCSE")
    session.add(subject)
session.commit()
def import_subject(filename, subject_name):
    subject = session.query(Subject).filter_by(name=subject_name).first()
    topic = Topic(name="General",subject_id = subject.id)
    session.add(topic)
    session.flush()
    with open(filename,"r",encoding="utf-8") as f:
        lines = f.readlines()

    reader = csv.reader(lines[2:],delimiter="\t")

    image_occlusion = 0
    good_cards = []

    for row in reader:
            if len(row) != 2: 
                print("Skipping bad line", row)
                continue
            question, answer = row
            question = question.replace('src="', 'src="http://127.0.0.1:8000/media/')
            answer = answer.replace('src="', 'src="http://127.0.0.1:8000/media/')
            if "io-wrapper" in question or "io-wrapper" in answer or "Toggle Masks" in question or "Toggle Masks" in answer:
                image_occlusion += 1
                continue
            good_cards.append((question,answer))
    for question, answer in good_cards:
        card = Card(question=question,answer=answer, topic_id=topic.id)
        session.add(card)

    session.commit()
    print(f"{subject_name}: imported {len(good_cards)} cards, skipped {image_occlusion} image occlusion")

import_subject("maths.txt", "Maths")
import_subject("physics.txt", "Physics")
import_subject("chemistry.txt", "Chemistry")
import_subject("biology.txt", "Biology")
import_subject("english.txt", "English")