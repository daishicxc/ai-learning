import os
import requests
from fastapi import FastAPI
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("DEEPSEEK_API_KEY")

app = FastAPI()
@app.get("/")
def read_root():
    return {"message": "欢迎来到我的 AI 接口后台！请访问 /docs 进行测试。"}
class ChatRequest(BaseModel):
    message: str
@app.post("/chat")
def chat_with_ai(request: ChatRequest):
    user_message = request.message
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    data = {
        "model": "deepseek-chat", 
        "messages": [{"role": "user", "content": user_message}]
    }
    response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
    if response.status_code == 200:
        ai_reply = response.json()["choices"][0]["message"]["content"]
        return {"reply": ai_reply}
    else:
        return {"error": "大模型请求失败"}