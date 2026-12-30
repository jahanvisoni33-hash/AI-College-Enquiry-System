
import json
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import joblib

DATA_DIR = Path(__file__).resolve().parent

# Load training examples
with open(DATA_DIR / "intent_training.json", "r", encoding="utf-8") as file:
    training_data = json.load(file)

questions = []
labels = []

for item in training_data:
    for example in item["examples"]:
        questions.append(example)
        labels.append(item["intent"])

# Create and train the ML model
model = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
    ("classifier", LogisticRegression(max_iter=1000))
])

model.fit(questions, labels)

# Save trained model
joblib.dump(model, DATA_DIR / "intent_model.joblib")

print("ML model trained successfully!")
print("Training examples:", len(questions))
print("Intents:", len(set(labels)))
