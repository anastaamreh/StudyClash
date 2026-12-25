from database import SessionLocal, Base, engine
from models import Question

SUBJECTS = [
    "Physics",
    "Chemistry",
    "Biology",
    "Mathematics",
    "Computer Science",
    "Medicine",
    "History",
    "Geography",
    "Psychology",
    "Astronomy",
]

SAMPLE_QUESTIONS = [
    {
        "subject": "Physics",
        "question_text": "What is the SI unit of electric resistance?",
        "options": ["Volt", "Ohm", "Ampere", "Watt"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "Physics",
        "question_text": "Which law states that force equals mass times acceleration?",
        "options": ["Newton's First Law", "Newton's Second Law", "Newton's Third Law", "Hooke's Law"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "Chemistry",
        "question_text": "What is the chemical symbol for Gold?",
        "options": ["Ag", "Gd", "Au", "Go"],
        "correct_index": 2,
        "difficulty": "easy",
    },
    {
        "subject": "Chemistry",
        "question_text": "What is the pH value of a neutral aqueous solution at 25 C?",
        "options": ["0", "5", "7", "14"],
        "correct_index": 2,
        "difficulty": "easy",
    },
    {
        "subject": "Biology",
        "question_text": "Which organelle is known as the powerhouse of the cell?",
        "options": ["Ribosome", "Mitochondrion", "Nucleus", "Golgi apparatus"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "Biology",
        "question_text": "Which macromolecule stores genetic information in most organisms?",
        "options": ["DNA", "Starch", "Lipid", "Cellulose"],
        "correct_index": 0,
        "difficulty": "easy",
    },
    {
        "subject": "Mathematics",
        "question_text": "What is the derivative of x^2 with respect to x?",
        "options": ["x", "2x", "x^2", "2"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "Mathematics",
        "question_text": "What is the sum of interior angles of a triangle?",
        "options": ["90 degrees", "180 degrees", "270 degrees", "360 degrees"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "Computer Science",
        "question_text": "What is the time complexity of binary search on a sorted array?",
        "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
        "correct_index": 1,
        "difficulty": "medium",
    },
    {
        "subject": "Computer Science",
        "question_text": "Which data structure follows the FIFO principle?",
        "options": ["Stack", "Queue", "Tree", "Graph"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "Medicine",
        "question_text": "Which organ produces insulin in the human body?",
        "options": ["Liver", "Pancreas", "Kidney", "Spleen"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "Medicine",
        "question_text": "What is the normal resting heart rate range for a healthy adult?",
        "options": ["30-50 bpm", "60-100 bpm", "110-140 bpm", "150-180 bpm"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "History",
        "question_text": "In which year did World War II end?",
        "options": ["1942", "1944", "1945", "1948"],
        "correct_index": 2,
        "difficulty": "easy",
    },
    {
        "subject": "History",
        "question_text": "Which ancient civilization built the pyramids of Giza?",
        "options": ["Romans", "Greeks", "Egyptians", "Babylonians"],
        "correct_index": 2,
        "difficulty": "easy",
    },
    {
        "subject": "Geography",
        "question_text": "Which is the largest ocean on Earth?",
        "options": ["Atlantic", "Indian", "Arctic", "Pacific"],
        "correct_index": 3,
        "difficulty": "easy",
    },
    {
        "subject": "Geography",
        "question_text": "Which river is the longest in South America?",
        "options": ["Nile", "Amazon", "Danube", "Yangtze"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "Psychology",
        "question_text": "What term describes a sustained increase in the general price level?",
        "options": ["Deflation", "Inflation", "Recession", "Subsidy"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "Psychology",
        "question_text": "In microeconomics, where does market equilibrium occur?",
        "options": ["Supply equals Demand", "Tax equals Cost", "Profit equals Zero", "Price equals Zero"],
        "correct_index": 0,
        "difficulty": "easy",
    },
    {
        "subject": "Astronomy",
        "question_text": "Which planet in our solar system is known as the Red Planet?",
        "options": ["Venus", "Mars", "Jupiter", "Mercury"],
        "correct_index": 1,
        "difficulty": "easy",
    },
    {
        "subject": "Astronomy",
        "question_text": "What is the name of the galaxy that contains our Solar System?",
        "options": ["Andromeda", "Milky Way", "Whirlpool", "Sombrero"],
        "correct_index": 1,
        "difficulty": "easy",
    },
]

def run_seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing = db.query(Question).count()
        if existing > 0:
            print(f"SEED_SKIPPED: {existing} questions already exist")
            return
        for item in SAMPLE_QUESTIONS:
            db.add(Question(**item))
        db.commit()
        print(f"SEED_OK: Inserted {len(SAMPLE_QUESTIONS)} questions across {len(SUBJECTS)} subjects")
    finally:
        db.close()

if __name__ == "__main__":
    run_seed()

