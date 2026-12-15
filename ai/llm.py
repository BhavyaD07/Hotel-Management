
import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing from .env file")

model = init_chat_model(
    model="openai/gpt-oss-120b",
    model_provider="groq",
    api_key=api_key,
    temperature=0
)


 



# def ask_ai(question: str):
#     try:
#         response = model.invoke(question)
#         return response.content
#     except Exception as e:
#         return f"AI Error: {str(e)}"