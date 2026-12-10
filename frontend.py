import gradio as gr
import requests
import json
def chat_with_frontend(message, history):
    url = "http://127.0.0.1:8000/chat"
    payload = {"message": message}
    try:
     response = requests.post(url, json=payload, stream=True)
    
     if response.status_code == 200:
        partial_message = ""
        for line in response.iter_lines():
            if line:
                chunk = line.decode('utf-8')
                if chunk.strip():
                    partial_message += chunk
                    yield partial_message
     else:
        yield f"请求后端失败，状态码：{response.status_code}"
    except requests.exceptions.ConnectionError:
        yield "❌ 无法连接到后端服务器，请检查 FastAPI 是否已启动！"
    except Exception as e:
        yield f"❌ 发生未知错误：{str(e)}"
demo = gr.ChatInterface(
    fn=chat_with_frontend,
    title="🖥️ 前后端分离版 AI 助手",
    description="我是前端，正在向 FastAPI 后端请求数据！"
)

if __name__ == "__main__":
    demo.launch()