import os
import json
import requests
import gradio as gr
import chromadb
from dotenv import load_dotenv
from chromadb.utils import embedding_functions

load_dotenv()
API_KEY = os.getenv("DEEPSEEK_API_KEY")

# ================= 1. 初始化工具 =================
# 天气工具
def get_weather(city):
    try:
        return requests.get(f"https://wttr.in/{city}?format=3", timeout=5).text.strip()
    except:
        return "天气查询失败"

# 知识库工具 (为了简单，启动时直接建个内存库)
print("正在初始化本地知识库...")
chroma_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name='BAAI/bge-small-zh-v1.5')
client = chromadb.Client() # 内存模式，网页重启会清空，适合演示
collection = client.get_or_create_collection(name="my_knowledge", embedding_function=chroma_ef)
collection.add(
    documents=[
        "老板的生日是10月1日，他喜欢喝茶。",
        "公司WiFi密码是 admin123456。",
        "本周五下午三点召开全员大会。"
    ],
    ids=["1", "2", "3"]
)
print("知识库准备就绪！")

def search_knowledge(query):
    results = collection.query(query_texts=[query], n_results=2)
    return "\n".join(results['documents'][0])

# ================= 2. 定义菜单 (Tools) =================
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的当前天气",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "城市名称（拼音）"}},
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge",
            "description": "当用户询问关于公司、老板、内部规定的私人问题时，检索本地知识库",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "搜索的关键词"}},
                "required": ["query"]
            }
        }
    }
]

# ================= 3. 网页交互逻辑 (核心) =================
def chat_agent(message, history):
    # 1. 把网页的 history 转换成大模型需要的格式
    messages = []
    for chat in history:
        if isinstance(chat, dict):
            messages.append({"role": chat["role"], "content": chat["content"]})
        elif isinstance(chat, list) or isinstance(chat, tuple):
            messages.append({"role": "user", "content": chat[0]})
            messages.append({"role": "assistant", "content": chat[1]})
    
    # 加上用户当前的问题
    messages.append({"role": "user", "content": message})
    
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    
    # 第一次请求：带着工具菜单
    data = {"model": "deepseek-chat", "messages": messages, "tools": tools}
    response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
    
    try:
        ai_msg = response.json()["choices"][0]["message"]
    except Exception as e:
        return f"请求出错：{response.text}"

    # 如果 AI 决定调用工具
    if ai_msg.get("tool_calls"):
        messages.append(ai_msg) # 加上 AI 的指令
        
        for tool_call in ai_msg["tool_calls"]:
            name = tool_call["function"]["name"]
            args = json.loads(tool_call["function"]["arguments"])
            
            # 执行工具
            if name == "get_weather":
                result = get_weather(args["city"])
            elif name == "search_knowledge":
                result = search_knowledge(args["query"])
            else:
                result = "未知工具"
                
            # 把结果追加到历史
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": result
            })
        # 第二次请求：拿结果去生成最终回答（第二版，开启流式输出）
        final_data = {
            "model": "deepseek-chat", 
            "messages": messages,
            "stream": True  # 告诉大模型：我要启动流式输出
        }
        # 注意请求里加了 stream=True
        final_res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=final_data, stream=True)
        
        # 逐行读取流式数据
        for line in final_res.iter_lines():
            if line:
                line_text = line.decode('utf-8')
                # 流式数据通常以 "data: " 开头
                if line_text.startswith("data: "):
                    data_str = line_text[6:] # 去掉 "data: " 前缀
                    if data_str == "[DONE]": # 结束标志
                        break
                    try:
                        chunk = json.loads(data_str)
                        delta = chunk["choices"][0]["delta"]
                        # 如果这个数据块里有文字内容，就用 yield 吐出来
                        if "content" in delta:
                            yield delta["content"]
                    except Exception:
                        pass # 忽略解析不完整的空包
    else:
        # 不需要工具，直接返回
        return ai_msg["content"]

#4. 搭建网页
demo = gr.ChatInterface(
    fn=chat_agent,
    title="🤖 终极智能管家 (Agentic RAG)",
    description="我能查天气，也能回答公司内部机密。问问我'青岛天气'或者'WiFi密码是多少'吧！",
    examples=["帮我查一下青岛的天气", "老板喜欢喝什么？", "公司在周五有什么安排？"]
)

if __name__ == "__main__":
    demo.launch()