r"""
AI Study Coach - Step 2: Progress tracking.

This module saves every quiz result into a small database file (progress.db)
and works out which topics are WEAK or MASTERED, using the rules in DESIGN.md:

  - Weak topic:     average below 60% over the last 2 quizzes on that topic.
  - Mastered topic: 80% or more in 2 quizzes in a row.

A "database" here is just a file (progress.db) that stores rows of data in a
table, a bit like a spreadsheet. We use SQLite, which is built into Python, so
there is nothing extra to install.
"""

import os
import json
import sqlite3
from datetime import datetime

# The database lives next to this file, so it is always found no matter where
# the program is started from.
DB_FILE = os.path.join(os.path.dirname(__file__), "progress.db")

# The pass marks from DESIGN.md.
WEAK_THRESHOLD = 60       # below this (averaged over last 2) = weak
MASTERED_THRESHOLD = 80   # this or above in 2 quizzes in a row = mastered


# ---------------------------------------------------------------------------
# Opening the database and making the table
# ---------------------------------------------------------------------------
def _get_conn():
    """Open the database file and make sure our table exists. Returns a connection."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # lets us read columns by name, e.g. row["score"]

    # "CREATE TABLE IF NOT EXISTS" makes the table the first time, then does
    # nothing on later runs. Each quiz becomes one row in this table.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS results (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,  -- a unique number per quiz
            date    TEXT    NOT NULL,                   -- when the quiz was taken
            topic   TEXT    NOT NULL,                   -- which topic
            score   INTEGER NOT NULL,                   -- how many correct
            total   INTEGER NOT NULL,                   -- how many questions
            wrong   TEXT    NOT NULL                    -- the missed questions (as JSON)
        )
        """
    )
    conn.commit()
    return conn


# ---------------------------------------------------------------------------
# 1. Save one quiz result
# ---------------------------------------------------------------------------
def save_result(topic, score, total, wrong_questions, date=None):
    """Save one finished quiz into the database.

    topic           - the topic name (text)
    score           - number of correct answers
    total           - number of questions (e.g. 5)
    wrong_questions - a list describing the questions the student got wrong
    date            - optional; defaults to right now
    """
    if date is None:
        date = datetime.now().isoformat(timespec="seconds")

    conn = _get_conn()
    try:
        # The ? marks are "placeholders". Passing values separately (not glued
        # into the text) is the safe way to use SQL - it avoids SQL injection.
        conn.execute(
            "INSERT INTO results (date, topic, score, total, wrong) VALUES (?, ?, ?, ?, ?)",
            (date, topic, score, total, json.dumps(wrong_questions)),
        )
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 2. Look at the history for one topic
# ---------------------------------------------------------------------------
def get_topic_stats(topic):
    """Return a simple summary of how the student is doing on one topic.

    Returns a dict:
      {
        "topic": the topic name,
        "attempts": how many quizzes taken on it,
        "percents": list of percentages, oldest first,
        "average": average percentage (whole number) or None,
        "last": the most recent percentage or None,
        "status": "new" | "weak" | "mastered" | "developing"
      }
    """
    conn = _get_conn()
    try:
        percents = _percents_for_topic(conn, topic)
    finally:
        conn.close()

    return {
        "topic": topic,
        "attempts": len(percents),
        "percents": percents,
        "average": round(sum(percents) / len(percents)) if percents else None,
        "last": percents[-1] if percents else None,
        "status": _status(percents),
    }


# ---------------------------------------------------------------------------
# 3. Weak topics (rule from DESIGN.md)
# ---------------------------------------------------------------------------
def get_weak_topics():
    """Return a list of topic names that are currently WEAK."""
    conn = _get_conn()
    try:
        return [t for t in _all_topics(conn) if _is_weak(_percents_for_topic(conn, t))]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 4. Mastered topics (rule from DESIGN.md)
# ---------------------------------------------------------------------------
def get_mastered_topics():
    """Return a list of topic names that are currently MASTERED."""
    conn = _get_conn()
    try:
        return [t for t in _all_topics(conn) if _is_mastered(_percents_for_topic(conn, t))]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Small private helpers (the "_" means "used inside this file only")
# ---------------------------------------------------------------------------
def _percents_for_topic(conn, topic):
    """Return the list of quiz percentages for one topic, OLDEST first."""
    rows = conn.execute(
        "SELECT score, total FROM results WHERE topic = ? ORDER BY date ASC, id ASC",
        (topic,),
    ).fetchall()
    # Turn each quiz into a percentage, e.g. 3 out of 5 -> 60.
    return [row["score"] / row["total"] * 100 for row in rows if row["total"]]


def _all_topics(conn):
    """Return every distinct topic that has at least one saved quiz."""
    rows = conn.execute("SELECT DISTINCT topic FROM results").fetchall()
    return [row["topic"] for row in rows]


def _is_weak(percents):
    """Weak = average below 60% over the LAST 2 quizzes (needs at least 2)."""
    if len(percents) < 2:
        return False
    last_two = percents[-2:]
    return (sum(last_two) / 2) < WEAK_THRESHOLD


def _is_mastered(percents):
    """Mastered = 80% or more in the last 2 quizzes in a row (needs at least 2)."""
    if len(percents) < 2:
        return False
    last_two = percents[-2:]
    return all(p >= MASTERED_THRESHOLD for p in last_two)


def _status(percents):
    """Turn a topic's history into one word for display."""
    if len(percents) == 0:
        return "new"
    if _is_mastered(percents):
        return "mastered"
    if _is_weak(percents):
        return "weak"
    return "developing"
