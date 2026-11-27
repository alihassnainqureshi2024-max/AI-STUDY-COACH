r"""
A tiny test to check that our Gemini connection works.
It sends one message to the AI and prints the reply.

Run it with:  .venv\Scripts\python.exe test_gemini.py
"""

import os
from dotenv import load_dotenv   # reads the .env file
from google import genai         # the Gemini library

# 1. Load the settings from the .env file into the program.
load_dotenv()

# 2. Read the two settings we saved in .env.
api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL")

# 3. Safety check: stop with a clear message if the key is missing.
if not api_key or api_key == "PASTE_YOUR_KEY_HERE":
    print("ERROR: No API key found.")
    print("Open the .env file and replace PASTE_YOUR_KEY_HERE with your real Gemini key.")
    raise SystemExit(1)

# 4. Connect to Gemini using the key.
client = genai.Client(api_key=api_key)

# 5. Send our question and get the answer back.
response = client.models.generate_content(
    model=model,
    contents="Say hello in one sentence",
)

# 6. Print what the AI replied.
print("Gemini replied:")
print(response.text)
