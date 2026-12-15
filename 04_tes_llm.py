import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

MODEL = "gemini-3.5-flash-lite"

respon = client.models.generate_content(
    model=MODEL,
    contents="Jawab singkat dalam bahasa Indonesia: apa kepanjangan RAG dalam AI?",
)
print(respon.text)