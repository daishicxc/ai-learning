import os
import json
import requests
from fastapi import FastAPI
from fastapi.responses import StreamingResponse # 引入流式响应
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
def generate_ai_response(user_message):
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    data = {
        "model": "deepseek-chat", 
        "messages": [{"role": "user", "content": user_message}],
        "stream": True
    }
    response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data, stream=True)
    for line in response.iter_lines():
        if line:
            line_text = line.decode('utf-8')
            if line_text.startswith("data: "):
                data_str = line_text[6:]
                if data_str == "[DONE]":
                    break
                try:
                    chunk = json.loads(data_str)
                    delta = chunk["choices"][0]["delta"]
                    if "content" in delta:
                        # 把拿到的字 yield 给 FastAPI
                        yield delta["content"]
                except Exception:
                    pass
@app.post("/chat")
def chat_with_ai(request: ChatRequest):
    return StreamingResponse(generate_ai_response(request.message), media_type="text/event-stream")