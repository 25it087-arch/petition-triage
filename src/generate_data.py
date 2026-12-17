import csv, os, random

rng = random.Random(42)  # fixed seed

# (english, tamil, tanglish, always_high)
ISSUES = {
    "water": [
        ("there is no drinking water supply", "குடிநீர் விநியோகம் இல்லை", "kudineer supply illa", False),
        ("the pipeline burst and water is wasting on the road", "குழாய் உடைந்து சாலையில் தண்ணீர் வீணாகிறது", "pipe udanju road la thanni veenaaguthu", False),
        ("the tap water is dirty and smells bad", "குழாய் தண்ணீர் அசுத்தமாக துர்நாற்றம் வீசுகிறது", "tap thanni asingama smell adikkudhu", False),
    ],
    "roads": [
        ("there is a big pothole on the main road", "பிரதான சாலையில் பெரிய குழி உள்ளது", "main road la periya pallam irukku", False),
        ("the road is badly damaged after the rain", "மழைக்குப் பிறகு சாலை மிகவும் சேதமடைந்துள்ளது", "mazhaikku apram road romba mosama irukku", False),
        ("an open manhole on the road is dangerous for vehicles", "சாலையில் திறந்த மேன்ஹோல் வாகனங்களுக்கு ஆபத்தாக உள்ளது", "road la open manhole irukku, vandi ku aabathu", True),
    ],

    "electricity": [
        ("there are frequent power cuts", "அடிக்கடி மின்வெட்டு ஏற்படுகிறது", "adikkadi current cut aaguthu", False),
        ("the street light is not working", "தெரு விளக்கு எரியவில்லை", "street light eriyala", False),
        ("an electric wire is hanging from the pole", "மின்கம்பத்திலிருந்து கம்பி தொங்குகிறது", "kambathula irundhu wire thongudhu", True),
    ],
    "sanitation": [
        ("garbage has not been collected for a week", "ஒரு வாரமாக குப்பை அள்ளப்படவில்லை", "oru vaaramaa kuppai edukkala", False),
        ("the drainage is overflowing on the street", "தெருவில் சாக்கடை நிரம்பி வழிகிறது", "theruvula sakkadai ongi odudhu", False),
        ("dead animals are lying on the road and spreading a smell", "இறந்த விலங்குகள் சாலையில் கிடந்து துர்நாற்றம் வீசுகிறது", "setha vilangu road la kedakku, smell adikkudhu", False),
    ],
    "health": [
        ("there is no doctor at the primary health centre", "ஆரம்ப சுகாதார நிலையத்தில் மருத்துவர் இல்லை", "PHC la doctor illa", False),
        ("mosquito breeding is causing fever cases", "கொசு பெருக்கத்தால் காய்ச்சல் பரவுகிறது", "kosu athigam, kaichal paravudhu", False),
        ("the ambulance did not arrive for a critical patient", "கவலைக்கிடமான நோயாளிக்கு ஆம்புலன்ஸ் வரவில்லை", "serious patient ku ambulance varala", True),
    ],
    "police": [

        ("chain snatching incidents are happening near the bus stop", "பேருந்து நிறுத்தம் அருகே செயின் பறிப்பு சம்பவங்கள் நடக்கின்றன", "bus stop pakkathula chain snatching nadakkudhu", True),
        ("drunk men are creating nuisance at night", "இரவில் குடிகாரர்கள் தொல்லை கொடுக்கின்றனர்", "night la kudikaaranga thollai pannraanga", False),
        ("vehicles are parked illegally and block the street", "வாகனங்கள் சட்டவிரோதமாக நிறுத்தப்பட்டு தெருவை அடைக்கின்றன", "vandi illegal ah park panni street block aagudhu", False),
    ],
}

LOCS = {
    "en": ["Anna Nagar", "Velachery", "Tambaram", "Porur", "Chromepet", "Adyar", "Guindy", "Perungudi"],
    "ta": ["அண்ணா நகர்", "வேளச்சேரி", "தாம்பரம்", "போரூர்", "குரோம்பேட்டை", "அடையாறு", "கிண்டி", "பெருங்குடி"],
}
LOCS["tg"] = LOCS["en"]

MOD = {  # urgency -> {lang: sentence}
    "high": {"en": "Children and elders are affected. Please act immediately.",
             "ta": "குழந்தைகளும் முதியவர்களும் பாதிக்கப்படுகின்றனர். உடனடி நடவடிக்கை தேவை.",
             "tg": "kuzhandhaigal, periyavanga paadhikkapadraanga. udane action edunga."},

    "medium": {"en": "This has been going on for three days.",
               "ta": "இது மூன்று நாட்களாக தொடர்கிறது.",
               "tg": "idhu moonu naalaa nadakkudhu."},
    "low": {"en": "Kindly look into this when possible.",
            "ta": "வசதிப்படி கவனிக்கவும்.",
            "tg": "time irukkum bodhu paarunga."},
}

# train = formal wrappers, test = casual wrappers (different style on purpose)
WRAP = {
    "train": {
        "en": ["Respected Sir/Madam, {issue} in {loc}. {mod}", "Petition: {issue} at {loc}. {mod}"],
        "ta": ["மதிப்பிற்குரிய ஐயா, {loc} பகுதியில் {issue}. {mod}", "மனு: {loc} - {issue}. {mod}"],
        "tg": ["Sir/Madam, {loc} la {issue}. {mod}", "Petition: {loc} area la {issue}. {mod}"],
    },
    "test": {

        "en": ["hi, {issue} near {loc} pls help. {mod}", "{loc}: {issue}!! {mod}"],
        "ta": ["{loc} ல {issue}, கவனிங்க. {mod}", "உதவி செய்யுங்கள், {issue} ({loc}). {mod}"],
        "tg": ["{loc} pakkam {issue} pls. {mod}", "bro {loc} la {issue}, check pannunga. {mod}"],
    },
}


def typo(text):
    words = text.split()
    idx = [i for i, w in enumerate(words) if len(w) > 4 and w.isascii()]
    if idx:
        i = rng.choice(idx)
        w = words[i]
        j = rng.randrange(1, len(w) - 1)
        words[i] = w[:j] + w[j + 1:]
    return " ".join(words)



def make(split, lang, dept, issue, urgency, loc, wrap_i=None):
    en, ta, tg, always_high = issue
    phrase = {"en": en, "ta": ta, "tg": tg}[lang]
    if always_high:
        urgency = "high"
    wrappers = WRAP[split][lang]
    w = wrappers[rng.randrange(len(wrappers))] if wrap_i is None else wrappers[wrap_i]
    text = w.format(issue=phrase, loc=loc, mod=MOD[urgency][lang])
    if split == "test" and lang != "ta" and rng.random() < 0.4:
        text = typo(text)
    return {"text": text, "department": dept, "urgency": urgency, "language": lang}


def build(split, n):

    rows = []
    langs = ["en"] * 4 + ["ta"] * 3 + ["tg"] * 3  # 40% / 30% / 30%
    for _ in range(n):
        dept = rng.choice(list(ISSUES))
        issue = rng.choice(ISSUES[dept])
        lang = rng.choice(langs)
        urg = rng.choice(["high", "medium", "low"])
        loc = rng.choice(LOCS[lang])
        rows.append(make(split, lang, dept, issue, urg, loc))
    return rows


def write(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()

        wr.writerows(rows)


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    train, test = build("train", 300), build("test", 90)
    for i, r in enumerate(train):
        r["id"] = f"T{i:03d}"
    for i, r in enumerate(test):
        r["id"] = f"X{i:03d}"
    cols = ["id", "text", "department", "urgency", "language"]
    write("data/train.csv", train, cols)
    write("data/test.csv", test, cols)

    # duplicate pairs: same issue + same place, different wording
    pairs = []

    for _ in range(25):
        dept = rng.choice(list(ISSUES))
        issue = rng.choice(ISSUES[dept])
        lang = rng.choice(["en", "ta", "tg"])
        loc = rng.choice(LOCS[lang])
        a = make("train", lang, dept, issue, "medium", loc, wrap_i=0)
        b = make("test", lang, dept, issue, "medium", loc, wrap_i=0)
        pairs.append({"text_a": a["text"], "text_b": b["text"], "department": dept})
    write("data/duplicate_pairs.csv", pairs, ["text_a", "text_b", "department"])
    print(f"train={len(train)} test={len(test)} dup_pairs={len(pairs)}")