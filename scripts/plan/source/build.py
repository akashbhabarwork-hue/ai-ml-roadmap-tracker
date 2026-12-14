"""Assemble the 12-week plan in the roadmap app's learnplan/v1 import format."""
import datetime as dt
import importlib
import json
import random
import sys

# ---- config ----
WEEKS_DIR = "/home/user/plan/weeks"
OUT_PATH = "/mnt/project-files/learning-plan/ai-ml-12-week-plan.json"
START = dt.date(2026, 12, 14)  # Monday
NUM_WEEKS = 12
WEEKDAY_MINUTES = 90  # about 45 lesson + 45 DSA
NEETCODE = {"title": "NeetCode roadmap (free video explanations per problem)", "url": "https://neetcode.io/roadmap", "type": "practice"}

sys.path.insert(0, WEEKS_DIR)
import dsa  # noqa: E402

QUIZ_SEED = 2026  # shuffles quiz options so the right answer isn't always in the same spot


def shuffle_quiz(quiz, rng):
    out = []
    for item in quiz:
        order = list(range(len(item["options"])))
        rng.shuffle(order)
        out.append({**item, "options": [item["options"][k] for k in order], "answer": order.index(item["answer"])})
    return out


def fmt(d):
    return d.strftime("%a %d %b").replace(" 0", " ")


def dsa_block(day_items):
    topics = []
    for t, _ in day_items:
        if t not in topics:
            topics.append(t)
    lines = []
    for _, slug in day_items:
        label = dsa.name(slug)
        if slug in dsa.HARD:
            label += " (hard, stretch: try 25 minutes, then read a solution)"
        lines.append(f"- {label}: https://leetcode.com/problems/{slug}/")
    text = (
        f"\n\n**DSA practice (about 45 minutes, Python), topic: {', '.join(topics)}**\n"
        + "\n".join(lines)
        + "\nFor each one, say the approach and its time and space complexity out loud before you code. "
        "If you're stuck after 20 minutes, watch the NeetCode explanation, then code it again yourself without looking."
    )
    res = [{"title": f"DSA: {dsa.name(s)} (LeetCode)", "url": f"https://leetcode.com/problems/{s}/", "type": "practice"} for _, s in day_items]
    return text, res


def build():
    sched = dsa.schedule(NUM_WEEKS * 5)
    rng = random.Random(QUIZ_SEED)
    modules = []
    for w in range(NUM_WEEKS):
        week = importlib.import_module(f"w{w + 1}").WEEK
        monday = START + dt.timedelta(days=7 * w)
        lessons = []
        weekdays = week["lessons"][:5]
        sunday = week["lessons"][5]
        for i, les in enumerate(weekdays):
            les = dict(les)
            day = monday + dt.timedelta(days=i)
            les["title"] = f"{fmt(day)} · {les['title']}"
            text, extra = dsa_block(sched[w * 5 + i])
            les["practice"] = les["practice"] + text
            les["resources"] = list(les["resources"]) + extra + [NEETCODE]
            les["minutes"] = WEEKDAY_MINUTES
            les["quiz"] = shuffle_quiz(les["quiz"], rng)
            lessons.append(les)
        sun = dict(sunday)
        sun["quiz"] = shuffle_quiz(sun["quiz"], rng)
        sun["title"] = f"{fmt(monday + dt.timedelta(days=6))} · Interview practice: {sun['title']}"
        lessons.append(sun)
        proj = dict(week["project"])
        proj["title"] = f"{fmt(monday + dt.timedelta(days=5))} · {proj['title']}"
        modules.append({"title": week["title"], "summary": week["summary"], "lessons": lessons, "project": proj})

    end = START + dt.timedelta(days=7 * NUM_WEEKS - 1)
    return {
        "schema": "learnplan/v1",
        "title": "12-week Python and AI/ML interview plan",
        "topic": "Python, machine learning, transformers, MLOps, ML system design and DSA",
        "level": "intermediate",
        "summary": (
            f"A day-by-day plan from {fmt(START)} {START.year} to {fmt(end)} {end.year}. "
            "Monday to Friday: one focused lesson with free resources and a small exercise, plus 2 to 3 LeetCode problems that build from arrays and hashing up to graphs and dynamic programming. "
            "Saturday: a mini project (weeks 1 to 8) or a design exercise (weeks 9 to 12). Sunday: a timed mock interview with model answers as flashcards. "
            "Weeks 1-2 ML fundamentals and metrics, 3-4 attention and transformers, 5-6 advanced Python, 7-8 MLOps and deployment using the plate model, 9-12 ML system design."
        ),
        "durationWeeks": NUM_WEEKS,
        "minutesPerDay": WEEKDAY_MINUTES,
        "outcomes": [
            "Explain bias and variance, precision and recall, regularization and backpropagation clearly and correctly",
            "Choose and compute the right metric for classification, regression and detection problems",
            "Explain self-attention and build a small transformer in PyTorch",
            "Write typed, tested, packaged Python, including async and concurrency",
            "Ship a model as an ONNX + FastAPI + Docker service with CI and monitoring",
            "Quantize and benchmark a model for on-device use and explain the trade-offs",
            "Run a 45-minute ML system design interview with a clear framework",
            "Solve 143 classic DSA problems in Python across all major patterns",
            "Tell two-minute project stories with numbers and answer behavioural questions with STAR",
        ],
        "prerequisites": [
            "Comfortable intermediate Python",
            "A laptop with Python 3.10+, PyTorch and scikit-learn installed",
            "A free LeetCode account",
            "Your plate detection project and data available for weeks 2, 7 and 8",
        ],
        "modules": modules,
        "capstone": {
            "title": "Portfolio and interview kit",
            "brief": "Turn the 12 weeks into material you can send to recruiters and use in interviews.",
            "steps": [
                "Collect the eight Saturday projects into repos with READMEs: problem, approach, results table, how to run.",
                "Put the four design write-ups (weeks 9 to 12) in one system-design folder with diagrams.",
                "Record a two-minute explanation of each of your three strongest projects.",
                "Make a one-page cheat sheet: formulas, design framework, DSA patterns and your project numbers.",
                "Update your resume bullets with measured results (latency, model size, mAP, throughput).",
                "Run one more full mock loop with a friend and fix the three weakest answers.",
            ],
        },
    }


if __name__ == "__main__":
    plan = build()
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)
    n = sum(len(m["lessons"]) for m in plan["modules"])
    print("modules", len(plan["modules"]), "lessons", n, "bytes", len(json.dumps(plan)))
