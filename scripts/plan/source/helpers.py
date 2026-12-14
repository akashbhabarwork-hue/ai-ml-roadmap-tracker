"""Small builders so each week file stays readable."""


def q(question, options, answer, explanation):
    return {"q": question, "options": options, "answer": answer, "explanation": explanation}


def card(front, back):
    return {"front": front, "back": back}


def res(title, url, kind="article"):
    return {"title": title, "url": url, "type": kind}


def yt(title, query):
    return res(title, "https://www.youtube.com/results?search_query=" + query.replace(" ", "+"), "video")


def lc(slug, name):
    return res(f"DSA warm-up: {name} (LeetCode)", f"https://leetcode.com/problems/{slug}/", "practice")


def lesson(title, objectives, content, key_points, resources, practice, quiz, cards, minutes=60, dsa=None):
    # dsa is ignored: daily DSA problems are added centrally by build.py from dsa.py
    return {
        "title": title,
        "minutes": minutes,
        "objectives": objectives,
        "content": content.strip(),
        "keyPoints": key_points,
        "resources": resources,
        "practice": practice.strip(),
        "quiz": quiz,
        "flashcards": cards,
    }


def mock(title, focus, questions, cards, quiz, resources):
    """Sunday interview practice lesson. questions: list of question strings for the mock."""
    qs = "\n".join(f"{i + 1}. {x}" for i, x in enumerate(questions))
    content = f"""
Sunday is interview day. Run a **timed mock interview** on this week's material, then review.

### How to run it (about 60 minutes)
1. Set the Focus timer for 40 minutes. Answer each question **out loud**, 2 to 3 minutes each, as if a panel at Infosys or Accenture asked it. Record at least two answers in the app.
2. Don't look anything up while answering. Mark each answer 0 (couldn't), 1 (partial) or 2 (clear and correct).
3. Compare with the model answers in this lesson's flashcards. Rewrite any 0 or 1 answer in your notes in five sentences or fewer.
4. Spend the last 15 minutes on one DSA problem from this week that you found hardest, timed, explaining as you code.

### Focus this week
{focus}

### Mock questions
{qs}
"""
    practice = "Record your answers to questions 1 and 2, play them back, and note one thing to say more clearly. Then do this lesson's flashcards and quiz."
    return lesson(title, ["Answer this week's interview questions out loud under time pressure", "Find and fix the weakest answers"],
                  content, ["Answer first, then explain why, then give a short example", "Use numbers from your own projects where you can", "Saying 'I don't know, but here is how I'd find out' beats guessing"],
                  resources, practice, quiz, cards, minutes=75)
