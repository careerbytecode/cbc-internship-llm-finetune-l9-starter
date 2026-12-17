"""The core of the fine-tune release gate: the evaluation rules of your Level 2 work in plain Python. Leaked questions make
a score worthless, forgetting general answers is a real cost, and a small gain is no reason to ship. No web code here."""
import ft2_data as DD

from app.my_set import SET   # Day 1 writes app/my_set.py with your set number;      # your set number: the shop whose models sample() measures
TITLE = "Fine-tune release gate"
MIN_GAIN = 3       # points of accuracy a new model must win
MAX_FORGOT = 2     # general answers it may forget
FIELDS = {"old_acc": {"type": "int", "min": 0, "max": 100}, "new_acc": {"type": "int", "min": 0, "max": 100},
          "leaked": {"type": "int", "min": 0, "max": 1000}, "forgot": {"type": "int", "min": 0, "max": 1000}}


def predict(x):
    """x = old and new accuracy (%), leaked eval questions, forgotten general answers. Returns label (ship / hold / block)."""
    gain = x["new_acc"] - x["old_acc"]
    if x["leaked"] > 0:
        return {"label": "block", "score": 100, "why": [f"{x['leaked']} eval questions are in the training data: score again without them"]}
    if x["forgot"] > MAX_FORGOT:
        return {"label": "hold", "score": 70, "why": [f"forgot {x['forgot']} general answers (max {MAX_FORGOT}): mix general chats back into training"]}
    if gain < MIN_GAIN:
        return {"label": "hold", "score": 50, "why": [f"gain {gain:+d} points is under {MIN_GAIN}: not worth a release"]}
    return {"label": "ship", "score": 10, "why": [f"gain {gain:+d} points on clean questions, forgot {x['forgot']}"]}


def _words(t):
    return " ".join(w for w in DD.words(t) if w not in ("pls", "please"))


_SEEN = {}         # measured once per run: the same numbers every time


def measure(s, new, old, clean=True):
    """Honest numbers for set s: accuracy of two models on the eval set (without leaked questions when clean)."""
    key = (s, new, old, clean)
    if key not in _SEEN:
        train = {_words(t["user"]) for t in DD.train_rows(s)}; ev = DD.eval_rows(s)
        leaked = [e for e in ev if _words(e["user"]) in train]; use = [e for e in ev if e not in leaked] if clean else ev
        right = {e["id"]: DD.answer(s, e["intent"], e["item"]) for e in use}

        def acc(m):
            said = DD.outputs(s, m)
            return round(100 * sum(said[i] == a for i, a in right.items()) / len(use))

        lost = lambda m: sum(g["said"] != g["answer"] for g in DD.general(s, m))
        _SEEN[key] = {"old_acc": acc(old), "new_acc": acc(new), "leaked": 0 if clean else len(leaked), "forgot": max(0, lost(new) - lost("base"))}
    return dict(_SEEN[key])


def sample(s, k):
    """v2 against v1 as first reported (leaks in), v2 on clean questions, and v1 against the base model."""
    return [lambda: measure(s, "v2", "v1", clean=False), lambda: measure(s, "v2", "v1"), lambda: measure(s, "v1", "base")][k % 3]()


CASES = [   # 8 releases a senior ML engineer checked
    ({"old_acc": 66, "new_acc": 78, "leaked": 0, "forgot": 0}, "ship"),
    ({"old_acc": 40, "new_acc": 66, "leaked": 0, "forgot": 1}, "ship"),
    ({"old_acc": 70, "new_acc": 75, "leaked": 0, "forgot": 2}, "ship"),
    ({"old_acc": 66, "new_acc": 80, "leaked": 5, "forgot": 0}, "block"),
    ({"old_acc": 66, "new_acc": 79, "leaked": 1, "forgot": 4}, "block"),
    ({"old_acc": 66, "new_acc": 78, "leaked": 0, "forgot": 4}, "hold"),
    ({"old_acc": 70, "new_acc": 71, "leaked": 0, "forgot": 0}, "hold"),
    ({"old_acc": 72, "new_acc": 70, "leaked": 0, "forgot": 1}, "hold"),
]
