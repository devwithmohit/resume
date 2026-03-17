import os

from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")
print("API KEY FOUND:", bool(api_key))

client = genai.Client(api_key=api_key)

for model in client.models.list():
    print(model.name)
