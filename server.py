import os
import json
import requests
from fastapi import FastAPI
from fastapi.responses import StreamingResponse # 引入流式响应
from pydantic import BaseModel
from dotenv import load_dotenv
from database import init_db, save_message, get_recent_messages

load_dotenv()
API_KEY = os.getenv("DEEPSEEK_API_KEY")

app = FastAPI()
init_db()
@app.get("/")
def read_root():
    return {"message": "欢迎来到我的 AI 接口后台！请访问 /docs 进行测试。"}
class ChatRequest(BaseModel):
    message: str
# 改造生成器函数
def generate_ai_response(user_message):
    # 1. 从数据库取出最近 5 条对话作为记忆
    history = get_recent_messages(limit=5)
    
    # 2. 把当前用户的话加进去
    history.append({"role": "user", "content": user_message})
    
    # 3. 把用户的提问先存进数据库
    save_message("user", user_message)
    
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    data = {
        "model": "deepseek-chat", 
        "messages": history, # 把带记忆的完整列表发给大模型
        "stream": True 
    }
    
    response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data, stream=True)
    
    ai_full_reply = "" # 找个本子，把 AI 吐出来的字全记下来，准备存进数据库
    
    for line in response.iter_lines():
        if line:
            line_text = line.decode('utf-8')
            if line_text.startswith("data: "):
                data_str = line_text[6:]
                if data_str == "[DONE]":
                    # AI 全部说完了，把它的完整回答存进数据库
                    save_message("assistant", ai_full_reply)
                    break
                try:
                    chunk = json.loads(data_str)
                    delta = chunk["choices"][0]["delta"]
                    if "content" in delta:
                        text = delta["content"]
                        ai_full_reply += text # 拼接到本子上
                        yield text # 流式发给前端
                except Exception:
                    pass

@app.post("/chat")
def chat_with_ai(request: ChatRequest):
    return StreamingResponse(generate_ai_response(request.message), media_type="text/event-stream")