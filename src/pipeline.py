import re
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# urgent word -> reason shown to the clerk (English, Tamil, Tanglish)
HIGH_KEYWORDS = {
    "flood": "Flooding may affect road safety",
    "வெள்ளம்": "Flooding may affect road safety",
    "immediately": "Citizen asks for immediate action",
    "urgent": "Marked urgent by citizen",
    "dangerous": "Danger to public safety",
    "critical": "Critical patient or situation",

    "hanging": "Hanging live wire is a safety risk",
    "snatching": "Crime reported near public place",
    "children": "Children are affected",
    "elders": "Elders are affected",
    "உடனடி": "Citizen asks for immediate action",
    "ஆபத்து": "Danger to public safety",
    "குழந்தை": "Children are affected",
    "கவலைக்கிடம்": "Critical patient or situation",
    "செயின் பறிப்பு": "Crime reported near public place",
    "udane": "Citizen asks for immediate action",
    "aabathu": "Danger to public safety",
    "kuzhandhai": "Children are affected",
    "serious": "Serious situation reported",
    "wire thongudhu": "Hanging live wire is a safety risk",
}
MEDIUM_KEYWORDS = ["three days", "மூன்று நாட்கள்", "moonu naal"]



def summarize(text):
    t = re.sub(r"^(Respected Sir/Madam,|Sir/Madam,|Petition:|மனு:|மதிப்பிற்குரிய ஐயா,)\s*", "", text.strip())
    first = re.split(r"(?<=[.!?])\s", t)[0]
    return first[:140]


class PetitionTriage:
    def __init__(self, train_csv="data/train.csv"):
        self.encoder = SentenceTransformer(MODEL_NAME)
        df = pd.read_csv(train_csv)
        self.corpus = df
        self.X = self.embed(df["text"].tolist())
        self.dept_clf = LogisticRegression(max_iter=3000, C=10).fit(self.X, df["department"])
        self.urg_clf = LogisticRegression(max_iter=3000, C=10).fit(self.X, df["urgency"])


    def embed(self, texts):
        return self.encoder.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    def predict(self, text, dup_threshold=0.75, top_k=3):
        v = self.embed([text])
        # department
        dp = self.dept_clf.predict_proba(v)[0]
        dept = self.dept_clf.classes_[dp.argmax()]
        dept_conf = float(dp.max())
        # urgency: rules first, then model
        low = text.lower()
        hit = next((k for k in HIGH_KEYWORDS if k.lower() in low), None)
        up = self.urg_clf.predict_proba(v)[0]
        if hit:
            urgency, reason = "high", HIGH_KEYWORDS[hit]

        else:
            urgency = self.urg_clf.classes_[up.argmax()]
            hit_m = next((k for k in MEDIUM_KEYWORDS if k.lower() in low), None)
            if hit_m and urgency == "low":
                urgency = "medium"
            reason = f"Model prediction (confidence {up.max():.0%})"
        # duplicates
        sims = self.X @ v[0]
        order = np.argsort(-sims)[:top_k]
        dups = [
            {"id": self.corpus.iloc[i]["id"], "text": self.corpus.iloc[i]["text"], "similarity": float(sims[i])}
            for i in order if sims[i] >= dup_threshold
        ]
        return {
            "department": dept,
            "dept_confidence": dept_conf,

            "urgency": urgency,
            "urgency_reason": reason,
            "summary": summarize(text),
            "duplicates": dups,
            "needs_review": dept_conf < 0.5,
        }


if __name__ == "__main__":
    t = PetitionTriage()
    samples = [
        "Sir, there is no drinking water in Adyar for 3 days. Children are sick, please act immediately.",
        "Velachery la oru vaaramaa kuppai edukkala, pls check pannunga",
        "தாம்பரம் ல தெரு விளக்கு எரியவில்லை, கவனிங்க.",
    ]
    for s in samples:

        print(s)
        print(t.predict(s), "\n")