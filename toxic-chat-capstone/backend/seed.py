"""
seed.py — populates the database with ~550 realistic mock messages, run
through the actual trained classifier (not random labels) so the seeded
data is internally consistent with what the live API would produce.

Run AFTER training the model:
    cd ml && python train.py --data data/sample_labeled_data.csv
    cd ../backend && python seed.py
"""
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from app.database import Base, engine, SessionLocal
from app.models import User, Message
from app.ml_service import get_toxicity_service

USERNAMES = [f"user_{i}" for i in range(1, 41)]

BENIGN_TEMPLATES = [
    "hey how's it going today",
    "great job on the presentation",
    "can we reschedule the meeting",
    "thanks so much for your help",
    "looking forward to the weekend",
    "does anyone know a good restaurant nearby",
    "the new update fixed my issue thanks",
    "congrats on the promotion well deserved",
    "let me know if you need anything",
    "this tutorial explained it really well",
    "good game everyone that was fun",
    "i appreciate you taking the time to explain",
    "nice work on the project everyone",
    "can you send me the file when you get a chance",
    "thanks for the quick response",
    "that was a great match well played",
    "welcome to the server glad to have you",
    "appreciate the feedback ill fix it",
    "have a great trip stay safe",
    "thank you for being patient with me",
]

TOXIC_TEMPLATES = [
    "you are so stupid and annoying",
    "shut up nobody asked you",
    "you're an idiot get lost",
    "i hate this stupid group",
    "you are worthless and useless",
    "get out of here loser",
    "nobody likes you just go away",
    "you're pathetic quit whining",
    "stop being such a moron",
    "you are the dumbest person here",
    "you're a disgusting waste of space",
    "quit crying you pathetic loser",
    "i cant stand how stupid you are",
    "nobody cares what you think moron",
    "stop talking you sound so dumb",
    "get lost you useless waste of time",
]

# Roughly 20% toxic overall — realistic for an unmoderated chat, not a worst-case sample.
def random_message_text():
    if random.random() < 0.20:
        return random.choice(TOXIC_TEMPLATES)
    return random.choice(BENIGN_TEMPLATES)


def random_timestamp():
    days_ago = int(random.random() ** 1.5 * 90)  # skew toward recent, like the e-commerce seed
    seconds_offset = random.randint(0, 86400)
    return datetime.utcnow() - timedelta(days=days_ago, seconds=-seconds_offset)


def seed(count: int = 550):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Message).count() > 0:
            print(f"Database already has {db.query(Message).count()} messages. "
                  f"Delete data/toxic_chat.db to reseed.")
            return

        service = get_toxicity_service()

        users = {}
        for name in USERNAMES:
            user = User(username=name)
            db.add(user)
            users[name] = user
        db.commit()

        for _ in range(count):
            username = random.choice(USERNAMES)
            user = users[username]
            text = random_message_text()
            result = service.classify(text)

            msg = Message(
                user_id=user.id,
                message_text=text,
                is_toxic=result["is_toxic"],
                toxicity_category=result["toxicity_category"],
                confidence_score=result["confidence_score"],
                created_at=random_timestamp(),
            )
            db.add(msg)
            if result["is_toxic"]:
                user.warning_count += 1
                if user.warning_count == 2:
                    user.muted_until = msg.created_at + timedelta(hours=24)
                elif user.warning_count >= 3:
                    user.is_banned = True

        db.commit()
        print(f"Seeded {count} messages across {len(USERNAMES)} users.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
