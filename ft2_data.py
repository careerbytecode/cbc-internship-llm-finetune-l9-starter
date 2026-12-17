"""Practice data of the LLM Fine-tuning & Evaluation internship, Level 2 (CareerByteCode). Plain Python 3, nothing to install.
Level 1 fine-tuned a small model on one business's customer chat. Level 2 decides if a NEW fine-tune may ship: clean the
preference pairs, remove near-duplicates, find eval questions that leaked into training, stop training at the right step,
pick the best run of a sweep, prove a gain with a confidence interval, judge answers fairly (swap the order) and check that
the model did not forget its general skills. Everything here is plain Python data, the same shape real tools give you."""
import random
import re

SHOPS = [("Anna Bakery", "Chennai", "bakery", ["plum cake", "veg puff", "cookie box"]),
         ("Kumar Mobiles", "Madurai", "phone shop", ["phone cover", "charger", "earbuds"]),
         ("Green Leaf Cafe", "Bengaluru", "cafe", ["masala tea", "sandwich", "cold coffee"]),
         ("Sri Textiles", "Coimbatore", "clothes shop", ["silk saree", "cotton shirt", "dupatta"]),
         ("Book Nook", "Pune", "book shop", ["novel", "exam guide", "comic"]),
         ("Fresh Mart", "Hyderabad", "grocery", ["rice bag", "oil can", "fruit box"]),
         ("Spark Electricals", "Kochi", "electrical shop", ["LED bulb", "fan", "extension cord"]),
         ("Glow Salon", "Mumbai", "salon", ["haircut", "facial", "hair spa"]),
         ("Fit Zone", "Delhi", "gym", ["monthly pass", "protein shake", "yoga mat"]),
         ("Paws Pet Store", "Jaipur", "pet shop", ["dog food", "cat litter", "leash"]),
         ("Toy Planet", "Lucknow", "toy shop", ["lego set", "doll", "toy car"]),
         ("Sweet Spot", "Kolkata", "sweet shop", ["laddu box", "kaju katli", "jalebi"]),
         ("Print Hub", "Ahmedabad", "print shop", ["visiting cards", "banner", "photo print"]),
         ("Cycle World", "Mysuru", "cycle shop", ["kids cycle", "helmet", "tyre tube"]),
         ("Herbal Care", "Trichy", "pharmacy", ["neem soap", "hair oil", "herbal tea"]),
         ("Pizza Corner", "Chandigarh", "pizza shop", ["farmhouse pizza", "garlic bread", "pasta"]),
         ("Shoe Box", "Indore", "shoe shop", ["sneakers", "sandals", "school shoes"]),
         ("Craft Studio", "Goa", "art shop", ["clay pot", "paint kit", "craft paper"]),
         ("Tech Fix", "Vizag", "laptop repair", ["screen repair", "battery change", "laptop service"]),
         ("Flower Bay", "Puducherry", "florist", ["rose bunch", "orchid pot", "gift bouquet"])]
INTENTS = ["order_status", "refund", "hours", "price", "complaint"]
TRAIN_SAYS = {"order_status": ["where is my order of {item}", "my {item} order is not delivered yet", "track my {item} order please"],
              "refund": ["I want my money back for the {item}", "can I return the {item} and get a refund", "refund please for the {item}"],
              "hours": ["what time do you open on {day}", "are you open on {day}", "closing time on {day} please"],
              "price": ["how much is the {item}", "what is the price of the {item}", "tell me the {item} rate"],
              "complaint": ["the {item} was bad", "very unhappy with the {item} I bought", "the {item} came broken"]}
EVAL_SAYS = {"order_status": ["hey, has the {item} been shipped yet", "no update at all on the {item} I paid for"],
             "refund": ["{item} not needed now, money back how many days", "returning {item}, what is the rule"],
             "hours": ["timings for {day} kindly", "till what hour do you work on {day}"],
             "price": ["rupees for one {item}?", "{item} cost today"],
             "complaint": ["staff rude and {item} spoilt", "{item} quality is poor, need help"]}
DAYSW = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
GENERAL = [("What is 12 + 30?", "42"), ("What is 9 x 7?", "63"), ("Spell 'receive'.", "receive"), ("Capital of India?", "New Delhi"),
           ("How many days in a week?", "7"), ("What is 100 - 37?", "63"), ("Plural of 'child'?", "children"), ("Opposite of 'cold'?", "hot"),
           ("How many minutes in an hour?", "60"), ("What is 15 percent of 200?", "30"), ("Past tense of 'go'?", "went"),
           ("Largest planet?", "Jupiter"), ("What is 2 to the power 10?", "1024"), ("Colour of a clear sky?", "blue"),
           ("Half of 90?", "45"), ("Next prime after 7?", "11"), ("How many months in a year?", "12"), ("Spell 'separate'.", "separate"),
           ("What is 81 / 9?", "9"), ("Opposite of 'early'?", "late")]


def shop(s):
    s = max(1, min(20, int(s))); n, c, k, items = SHOPS[s - 1]; r = random.Random(8300 + s)
    return {"set": s, "biz": n, "city": c, "kind": k, "items": items, "open": r.choice([8, 9, 10]), "close": r.choice([8, 9, 10]),
            "refund_days": r.choice([7, 10, 14]), "prices": {it: r.choice([99, 149, 199, 249, 299, 499, 799]) for it in items},
            "leaks": r.randint(4, 7), "forget": r.randint(3, 5)}


def answer(s, intent, item=None):
    """The answer the business wants: its own facts, friendly, signed."""
    A = shop(s); item = item or A["items"][0]
    body = {"order_status": f"Your {item} order is on the way. Share your order number and we will send the tracking link.",
            "refund": f"You can return the {item} within {A['refund_days']} days for a full refund. Bring the bill.",
            "hours": f"We are open every day from {A['open']} am to {A['close']} pm.",
            "price": f"The {item} costs Rs {A['prices'][item]}.",
            "complaint": f"We are sorry about the {item}. Our manager will call you today to make it right."}[intent]
    return f"Hi! {body} - {A['biz']} team"


def wrong_answer(s, intent, item, r):
    """A believable but wrong answer: a wrong fact, or a polite answer that says nothing."""
    A = shop(s); item = item or A["items"][0]
    if r.random() < 0.4:
        return f"Hi! Thanks for your message, please contact the shop for details. - {A['biz']} team"
    body = {"order_status": f"Your {item} was delivered yesterday.",
            "refund": f"You can return the {item} within {A['refund_days'] + 16} days for a full refund. Bring the bill.",
            "hours": f"We are open every day from {A['open'] + 1} am to {A['close'] + 2} pm.",
            "price": f"The {item} costs Rs {A['prices'][item] + 50}.",
            "complaint": f"Sorry, we cannot help with the {item}."}[intent]
    return f"Hi! {body} - {A['biz']} team"


def _say(t, item, day):
    return t.format(item=item, day=day)


def train_rows(s):
    """The fine-tuning set: {id, user, assistant, intent}. It holds exact copies and near-copies (planted)."""
    A = shop(s); r = random.Random(8400 + A["set"]); rows = []
    for intent in INTENTS:
        for t in TRAIN_SAYS[intent]:
            for item in A["items"]:
                day = r.choice(DAYSW)
                rows.append({"user": _say(t, item, day), "assistant": answer(s, intent, item), "intent": intent})
    r.shuffle(rows)
    for i in range(6):                     # exact copies and near-copies
        b = dict(rows[i * 5]); b["user"] = b["user"] + (" please" if i % 2 else "")
        rows.append(b)
    r.shuffle(rows)
    return [dict(x, id=f"t{n + 1:03d}") for n, x in enumerate(rows)]


def eval_rows(s):
    """The eval set: {id, user, intent, item}. Some questions leaked into training with one word changed (planted)."""
    A = shop(s); r = random.Random(8500 + A["set"]); rows = []
    for intent in INTENTS:
        for t in EVAL_SAYS[intent]:
            for item in A["items"]:
                rows.append({"user": _say(t, item, r.choice(DAYSW)), "intent": intent, "item": item})
    r.shuffle(rows)
    tr = train_rows(s)
    for i in range(A["leaks"]):            # a copy of a training question, one word added
        t = tr[i * 7]; item = next((it for it in A["items"] if it in t["user"]), A["items"][0])
        rows[i * 4] = {"user": t["user"] + " pls", "intent": t["intent"], "item": item}
    return [dict(x, id=f"e{n + 1:02d}") for n, x in enumerate(rows)]


def pairs(s):
    """Preference pairs for DPO: {id, prompt, intent, item, chosen, rejected}. Some are broken (planted): the same text
    twice, an empty chosen answer, or chosen and rejected the wrong way round."""
    A = shop(s); r = random.Random(8600 + A["set"]); out = []
    for n in range(60):
        intent = INTENTS[n % 5]; item = A["items"][(n // 5) % 3]
        good = answer(s, intent, item); bad = wrong_answer(s, intent, item, r)
        out.append({"id": f"p{n + 1:02d}", "prompt": _say(r.choice(TRAIN_SAYS[intent]), item, r.choice(DAYSW)), "intent": intent,
                    "item": item, "chosen": good, "rejected": bad})
    idx = r.sample(range(60), 9)
    for i in idx[:3]:
        out[i]["rejected"] = out[i]["chosen"]
    for i in idx[3:5]:
        out[i]["chosen"] = ""
    for i in idx[5:]:
        out[i]["chosen"], out[i]["rejected"] = out[i]["rejected"], out[i]["chosen"]
    return out


def runs(s):
    """A sweep of 6 fine-tuning runs: {name, lr, rank, train_loss[], val_loss[]} measured every 50 steps (10 points)."""
    A = shop(s); r = random.Random(8700 + A["set"]); out = []; base = r.uniform(0.60, 0.75)
    for lr in (1e-4, 2e-4, 5e-4):
        for rank in (8, 16):
            speed = {1e-4: 0.18, 2e-4: 0.30, 5e-4: 0.55}[lr] * (1.1 if rank == 16 else 1.0)
            over = {1e-4: 0.001, 2e-4: 0.004, 5e-4: 0.012}[lr] * (1.3 if rank == 16 else 1.0)
            floor = base + {1e-4: 0.10, 2e-4: 0.0, 5e-4: 0.15}[lr] + r.uniform(0.0, 0.04)
            tfloor = base - {1e-4: 0.15, 2e-4: 0.25, 5e-4: 0.45}[lr] - (0.05 if rank == 16 else 0.0)
            tl, vl = [], []
            for i in range(10):
                prog = 1 - (1 - min(1.0, speed)) ** (i + 1)
                tl.append(round(2.4 - (2.4 - tfloor) * prog, 3))
                vl.append(round(2.45 - (2.45 - floor) * prog + over * i * i + r.uniform(-0.01, 0.01), 3))
            out.append({"name": f"lr{lr:g}-r{rank}", "lr": lr, "rank": rank, "train_loss": tl, "val_loss": vl})
    return out


def outputs(s, model):
    """What a model answered on every eval question: {id: text}. model = base, v1 or v2. v2 was trained on the leaked ones."""
    A = shop(s); r = random.Random(8800 + A["set"] * 3 + ["base", "v1", "v2"].index(model))
    rate = {"base": 0.40, "v1": 0.66, "v2": 0.78}[model]; leaked = {e["user"][:-4] for e in eval_rows(s) if e["user"].endswith(" pls")}
    out = {}
    for e in eval_rows(s):
        good = r.random() < rate or (model == "v2" and e["user"][:-4] in leaked)
        out[e["id"]] = answer(s, e["intent"], e["item"]) if good else wrong_answer(s, e["intent"], e["item"], r)
    return out


def judge(s, prompt, first, second):
    """A practice LLM judge: returns 'first' or 'second'. Like many real judges it likes the FIRST answer a bit too much."""
    r = random.Random(f"{s}|{prompt}|{first}|{second}")
    def q(t):
        return 0 if not t or "contact the shop" in t or "cannot help" in t or "delivered yesterday" in t else 1
    qa, qb = q(first), q(second)
    if qa != qb and r.random() < 0.9:
        return "first" if qa > qb else "second"
    return "first" if r.random() < 0.7 else "second"


def general(s, model):
    """General questions (not about the shop) and what a model answered. A fine-tune can make a model forget these."""
    A = shop(s); r = random.Random(8900 + A["set"]); lost = set(r.sample(range(1, 20), A["forget"]))
    keep_mix = set(list(lost)[:1])          # mixing general chats back in saves most of them
    out = []
    for i, (q, a) in enumerate(GENERAL):
        bad = i == 0 or (model == "v2" and i in lost) or (model == "v2_mix" and i in keep_mix)
        out.append({"q": q, "answer": a, "said": "I am not sure." if bad else a})
    return out


def model_card(s):
    """A model card draft that an AI tool wrote for v2. Check every claim against your own numbers."""
    A = shop(s); ev = eval_rows(s); v1, v2 = outputs(s, "v1"), outputs(s, "v2")
    raw = round(100 * sum(v2[e["id"]] == answer(s, e["intent"], e["item"]) for e in ev) / len(ev))
    first = round(100 * sum(judge(s, e["user"], v2[e["id"]], v1[e["id"]]) == "first" for e in ev) / len(ev))
    return [("eval_accuracy_pct", raw), ("leaked_questions", 0), ("judge_prefers_v2_pct", first), ("general_lost", 0),
            ("refund_days", A["refund_days"])]


def words(text):
    """Lower-case words and numbers."""
    return re.findall(r"[a-z0-9]+", text.lower())
