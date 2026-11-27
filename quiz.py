r"""
AI Study Coach - Step 1: Quiz generation and marking.

What this program does:
  1. Shows the O Level Computer Science (2210) topic list and lets you pick one.
  2. Asks Gemini to write 5 multiple-choice questions (MCQs) on that topic,
     returned as structured JSON (question, 4 options, correct option, explanation).
  3. Asks you the questions one at a time in the terminal (you answer A/B/C/D).
  4. At the end it shows your score and explains every question you got wrong.
  5. If anything goes wrong (no internet, Gemini busy/rate-limited, or a bad
     reply), it shows a friendly message instead of crashing.

Run it with:  .venv\Scripts\python.exe quiz.py
"""

import os
import json
import time

from dotenv import load_dotenv          # reads the .env file (our key + model)
from google import genai                # the Gemini library
from google.genai import errors, types  # errors = Gemini error types; types = settings

import progress                         # our own Step 2 module: saves scores to progress.db


# ---------------------------------------------------------------------------
# The topic list, taken straight from DESIGN.md.
# Each entry is (topic name, paper number). The paper number lets us ask for
# code-reading questions on the Paper 2 (programming/logic) topics.
# ---------------------------------------------------------------------------
TOPICS = [
    ("Data representation", 1),
    ("Data transmission", 1),
    ("Hardware", 1),
    ("Software", 1),
    ("The internet and its uses", 1),
    ("Automated and emerging technologies", 1),
    ("Algorithm design and problem-solving", 2),
    ("Programming (pseudocode concepts)", 2),
    ("Databases (including basic SQL)", 2),
    ("Boolean logic", 2),
]

LETTERS = ["A", "B", "C", "D"]  # the four answer labels, used all over the program


# ---------------------------------------------------------------------------
# 1. Connect to Gemini
# ---------------------------------------------------------------------------
def make_client():
    """Read the key + model from .env and return a ready-to-use Gemini client.

    Returns a tuple: (client, model_name).
    Stops the program politely if the key is missing.
    """
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"  # fall back to a sensible model

    if not api_key or api_key == "PASTE_YOUR_KEY_HERE":
        print("No API key found.")
        print("Open the .env file and set GEMINI_API_KEY to your real Gemini key.")
        raise SystemExit(1)

    return genai.Client(api_key=api_key), model


# ---------------------------------------------------------------------------
# 2. Let the student choose a topic
# ---------------------------------------------------------------------------
def choose_topic():
    """Print the numbered topic list and return the (name, paper) the user picks."""
    print("Choose a topic to be quizzed on:\n")

    print("Paper 1 - Computer Systems")
    for number, (name, paper) in enumerate(TOPICS, start=1):
        if paper == 1:
            print(f"  {number}. {name}")

    print("\nPaper 2 - Algorithms, Programming and Logic")
    for number, (name, paper) in enumerate(TOPICS, start=1):
        if paper == 2:
            print(f"  {number}. {name}")

    # Keep asking until we get a valid number from 1 to 10.
    while True:
        choice = input("\nType the topic number (1-10) and press Enter: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(TOPICS):
            return TOPICS[int(choice) - 1]
        print("Please type a number from 1 to 10.")


# ---------------------------------------------------------------------------
# 3. Build the instruction we send to Gemini
# ---------------------------------------------------------------------------
def build_prompt(topic, paper):
    """Create the text prompt that tells Gemini exactly what to write."""
    prompt = (
        "You are an expert Cambridge O Level Computer Science (2210) examiner.\n"
        f'Write EXACTLY 5 multiple-choice questions on the topic: "{topic}".\n'
        "Rules:\n"
        "- Each question has exactly 4 options labelled A, B, C, D.\n"
        "- Exactly one option is correct.\n"
        "- Match the difficulty and wording style of the real O Level 2210 exam.\n"
        "- Each question must be clear and able to stand on its own.\n"
        "- Give a short (1-2 sentence) explanation of why the correct answer is right.\n"
    )

    # Paper 2 is the programming/logic paper, so ask for code-reading style questions.
    if paper == 2:
        prompt += (
            "- This is a Paper 2 topic, so include some CODE-READING questions, "
            "for example: 'What is the output of this pseudocode?', trace-table "
            "questions, or Boolean logic / logic gate questions. "
            "Put any pseudocode or logic expression inside the question text.\n"
        )

    # Describe the EXACT JSON shape we want back, so it is easy to read in code.
    prompt += (
        "\nReturn ONLY valid JSON (no extra words, no markdown fences). "
        "It must be a list of 5 objects with this exact shape:\n"
        "[\n"
        "  {\n"
        '    "question": "the question text (include any pseudocode here)",\n'
        '    "options": {"A": "...", "B": "...", "C": "...", "D": "..."},\n'
        '    "correct_option": "A",\n'
        '    "explanation": "why the correct answer is right"\n'
        "  }\n"
        "]\n"
    )
    return prompt


# ---------------------------------------------------------------------------
# 4. Ask Gemini for the quiz (with retries + friendly errors)
# ---------------------------------------------------------------------------
def generate_quiz(client, model, topic, paper, max_attempts=3):
    """Ask Gemini for 5 questions.

    Returns a tuple: (quiz, error_message).
      - If it worked:  (list_of_questions, None)
      - If it failed:  (None, "a friendly reason")
    """
    prompt = build_prompt(topic, paper)

    for attempt in range(1, max_attempts + 1):
        try:
            # Ask Gemini. response_mime_type tells it to reply with pure JSON.
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.7,  # a little variety so quizzes are not identical
                ),
            )

        except errors.APIError as api_error:
            # Gemini answered, but with an error code. Handle the common ones kindly.
            code = getattr(api_error, "code", None)

            # 429 = too many requests (rate limit), 503 = servers busy.
            # These are usually temporary, so wait a moment and try again.
            if code in (429, 503) and attempt < max_attempts:
                print(f"   Gemini is busy (error {code}). "
                      f"Retrying in 5 seconds... (try {attempt} of {max_attempts})")
                time.sleep(5)
                continue

            if code == 429:
                return None, "Gemini's rate limit was hit. Please wait about a minute and try again."
            if code == 503:
                return None, "Gemini's servers are busy right now. Please try again shortly."
            if code in (401, 403):
                return None, "Your API key was rejected. Check GEMINI_API_KEY in your .env file."
            return None, f"Gemini returned an error ({code}): {getattr(api_error, 'message', api_error)}"

        except Exception:
            # Anything else here is almost always a network problem.
            return None, "Could not reach Gemini. Please check your internet connection and try again."

        # We got a reply - now try to turn it into a clean quiz.
        quiz, parse_error = parse_quiz(response.text)
        if parse_error:
            # The reply was not in the shape we need. Ask one more time if we can.
            if attempt < max_attempts:
                print("   Gemini's reply was not in the right format. Asking again...")
                continue
            return None, parse_error

        return quiz, None  # success!

    return None, "Could not get a good quiz after several tries. Please try again later."


# ---------------------------------------------------------------------------
# 5. Turn Gemini's JSON text into a clean, checked list of questions
# ---------------------------------------------------------------------------
def parse_quiz(text):
    """Read Gemini's JSON text and check it has everything we need.

    Returns (quiz, error_message) - one will be None.
    """
    if not text or not text.strip():
        return None, "Gemini sent an empty reply."

    cleaned = _strip_code_fences(text.strip())

    # Try to read the text as JSON. If it is broken, say so politely.
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return None, "Gemini's reply could not be read as a quiz (bad JSON)."

    # Sometimes a model wraps the list inside an object like {"questions": [...]}.
    if isinstance(data, dict):
        for key in ("questions", "quiz", "mcqs", "data"):
            if isinstance(data.get(key), list):
                data = data[key]
                break

    if not isinstance(data, list) or len(data) == 0:
        return None, "Gemini did not send a proper list of questions."

    # Check each question and tidy it into a standard shape.
    quiz = []
    for item in data:
        question, problem = _normalise_question(item)
        if problem:
            return None, f"Gemini's quiz was missing something ({problem})."
        quiz.append(question)

    return quiz, None


def _strip_code_fences(text):
    """Remove ```json ... ``` wrappers if Gemini adds them by mistake."""
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):   # drop the opening ``` or ```json
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):  # drop the closing ```
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def _normalise_question(item):
    """Check one raw question and return a clean version.

    Returns (clean_question, None) or (None, "what was wrong").
    """
    if not isinstance(item, dict):
        return None, "a question was not in the right shape"

    question = item.get("question")
    options = item.get("options")
    correct = item.get("correct_option")
    explanation = item.get("explanation", "")

    if not isinstance(question, str) or not question.strip():
        return None, "a question had no text"

    # Options can arrive as a dict {"A": ...} or a list [...]; accept both.
    if isinstance(options, list):
        if len(options) != 4:
            return None, "a question did not have exactly 4 options"
        options = {LETTERS[i]: str(options[i]) for i in range(4)}
    elif isinstance(options, dict):
        if not all(letter in options for letter in LETTERS):
            return None, "a question was missing some A/B/C/D options"
        options = {letter: str(options[letter]) for letter in LETTERS}
    else:
        return None, "a question's options were missing"

    # Work out which letter is the correct one.
    correct_letter = _to_letter(correct, options)
    if correct_letter is None:
        return None, "a question did not clearly mark the correct option"

    return {
        "question": question.strip(),
        "options": options,
        "correct_option": correct_letter,
        "explanation": str(explanation).strip(),
    }, None


def _to_letter(correct, options):
    """Turn Gemini's correct answer into a letter A/B/C/D, or None if unclear.

    We only accept things we can be SURE about, because guessing could mark a
    student's answer wrongly:
      - a letter such as "B"
      - the full text of the correct option (we match it back to its letter)
    A bare number like 3 is rejected on purpose: it is ambiguous (is it the
    3rd option, or position 3 counting from 0?), so we ask Gemini again instead.
    """
    if isinstance(correct, str):
        text = correct.strip()
        if text.upper() in LETTERS:          # already a letter like "B"
            return text.upper()
        for letter in LETTERS:               # or the full answer text
            if options[letter].strip().lower() == text.lower():
                return letter

    return None  # anything else is unclear - treat as a bad reply


# ---------------------------------------------------------------------------
# 6. Ask the questions one at a time
# ---------------------------------------------------------------------------
def ask_questions(quiz):
    """Show each question, collect the answer, and record whether it was right."""
    results = []
    for number, question in enumerate(quiz, start=1):
        print("\n" + "-" * 50)
        print(f"Question {number} of {len(quiz)}")
        print(question["question"])
        for letter in LETTERS:
            print(f"  {letter}) {question['options'][letter]}")

        answer = ask_letter()
        results.append({
            "question": question,
            "your_answer": answer,
            "is_correct": answer == question["correct_option"],
        })
    return results


def ask_letter():
    """Keep asking until the user types A, B, C or D. Returns the letter."""
    while True:
        answer = input("Your answer (A/B/C/D): ").strip().upper()
        if answer in LETTERS:
            return answer
        print("Please type A, B, C or D.")


# ---------------------------------------------------------------------------
# 7. Show the score and explain mistakes
# ---------------------------------------------------------------------------
def show_results(topic, results):
    """Print the final score and go through every question the user got wrong."""
    total = len(results)
    score = sum(1 for r in results if r["is_correct"])
    percent = round(score / total * 100)

    print("\n" + "=" * 50)
    print(f" RESULTS - {topic}")
    print("=" * 50)
    print(f"You scored {score} out of {total}  ({percent}%)")

    wrong = [r for r in results if not r["is_correct"]]
    if not wrong:
        print("\nPerfect! You got every question right. Well done!")
        return

    print(f"\nLet's go through the {len(wrong)} you missed:\n")
    for number, r in enumerate(results, start=1):
        if r["is_correct"]:
            continue
        question = r["question"]
        correct = question["correct_option"]
        your = r["your_answer"]
        print(f"Question {number}: {question['question']}")
        print(f"  Your answer:    {your}) {question['options'][your]}")
        print(f"  Correct answer: {correct}) {question['options'][correct]}")
        print(f"  Why: {question['explanation']}")
        print()


# ---------------------------------------------------------------------------
# 8. Save the result and show a short progress summary (Step 2)
# ---------------------------------------------------------------------------
def record_progress(topic, results):
    """Save this quiz to the database and print how the topic is going."""
    score = sum(1 for r in results if r["is_correct"])
    total = len(results)

    # Build a small record of the questions that were missed (to store).
    wrong = [
        {
            "question": r["question"]["question"],
            "your_answer": r["your_answer"],
            "correct_option": r["question"]["correct_option"],
        }
        for r in results if not r["is_correct"]
    ]

    # Saving should never crash the quiz, so guard it.
    try:
        progress.save_result(topic, score, total, wrong)
        stats = progress.get_topic_stats(topic)
        weak = progress.get_weak_topics()
        mastered = progress.get_mastered_topics()
    except Exception:
        print("\n(Note: your progress could not be saved this time.)")
        return

    # A friendly one-line-per-fact summary.
    print("-" * 50)
    print("YOUR PROGRESS")
    print(f"  {topic}: {stats['attempts']} quiz(zes) taken, "
          f"average {stats['average']}%  [{stats['status'].upper()}]")
    if mastered:
        print("  Mastered so far: " + ", ".join(mastered))
    if weak:
        print("  Needs more work: " + ", ".join(weak))
    print("-" * 50)


# ---------------------------------------------------------------------------
# 9. Tie everything together
# ---------------------------------------------------------------------------
def main():
    print("=" * 50)
    print(" AI STUDY COACH - Quiz")
    print(" O Level Computer Science (2210)")
    print("=" * 50 + "\n")

    client, model = make_client()
    topic, paper = choose_topic()

    print(f"\nGenerating 5 questions on '{topic}'... (this can take a few seconds)")
    quiz, error = generate_quiz(client, model, topic, paper)

    # If the quiz could not be made, explain why and stop calmly.
    if error:
        print("\nSorry - I could not make a quiz right now.")
        print("Reason: " + error)
        return

    results = ask_questions(quiz)
    show_results(topic, results)
    record_progress(topic, results)  # Step 2: save score + show progress


# This runs main() only when you start the file directly (not when imported).
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        # The user pressed Ctrl+C - exit nicely instead of showing a scary error.
        print("\n\nQuiz cancelled. See you next time!")
