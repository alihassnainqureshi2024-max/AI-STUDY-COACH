# AI Study Coach — Design Decisions

**Project:** AI Study Coach — an agentic study assistant.

**Who is it for:** Cambridge O Level Computer Science (2210) students, starting with me and my classmates.

**First subject:** O Level Computer Science (2210) only.

---

## Topics

### Paper 1 — Computer Systems
1. Data representation
2. Data transmission
3. Hardware
4. Software
5. The internet and its uses
6. Automated and emerging technologies

### Paper 2 — Algorithms, Programming and Logic
7. Algorithm design and problem-solving
8. Programming (pseudocode concepts)
9. Databases (including basic SQL)
10. Boolean logic

---

## Quiz Format
- 5 MCQs per quiz
- 4 options each, one correct answer
- A short explanation for each question
- For Paper 2 topics, include **code-reading questions** in MCQ form (e.g. "What is the output of this pseudocode?", trace table and logic gate questions)

---

## Progress Definitions
- **Weak topic:** average below 60% over my last 2 quizzes on that topic.
- **Mastered topic:** 80% or more in 2 quizzes in a row.

---

## When to Re-plan
The **student** chooses in their settings. Options:
- After every quiz *(default)*
- Once a week (on a day the student picks)
- Only when the student asks the agent

The student can change this setting any time.

---

## How to Re-plan
- Weak topics get **double time**.
- Mastered topics only get a **quick review once a week**.
- Paper 1 and Paper 2 topics stay **balanced** so neither paper is ignored.

---

## Student Settings (entered at first setup, changeable later)
- **Daily study time:** each student enters their own when they first set up the app (e.g. 45 minutes on school days, 90 minutes on weekends), and can change it later in settings.
- **Exam date:** each student enters their own exam date when they first set up the app.

---

## Future Subjects
The app must be built so new subjects can be added later **without changing the code**.

- Store each subject's topic list in its own file (e.g. `subjects/computer_science.json`).
- Adding a subject should only mean adding a new topic file.
- **Planned future subjects:** Maths, Physics, Chemistry.
