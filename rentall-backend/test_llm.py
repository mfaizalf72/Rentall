import os
from dotenv import load_dotenv
from google import genai

# Load secrets from .env
load_dotenv()

# 1. Initialize the modern client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# 2. Generate the content
response = client.models.generate_content(
    model='gemini-3.8-flash',
    contents='Explain what an API is in one short sentence.'
)

# 3. Output the result
print(response.text)