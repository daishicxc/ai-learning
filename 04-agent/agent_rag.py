import os
import json
import requests
import chromadb
from dotenv import load_dotenv
from chromadb.utils import embedding_functions

load_dotenv()
API_KEY = os.getenv("DEEPSEEK_API_KEY")

print("正在初始化本地知识库...")
chroma_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name='BAAI/bge-small-zh-v1.5')
client = chromadb.PersistentClient(path="./my_vector_db_agent")
collection = client.get_or_create_collection(name="my_knowledge", embedding_function=chroma_ef)

#：为了测试，塞几段假数据进去
if collection.count() == 0:
    collection.add(
        documents=[
            "老板的生日是10月1日，他喜欢喝茶。",
            "公司WiFi密码是 admin123456。",
            "本周五下午三点召开全员大会。"
        ],
        ids=["1", "2", "3"]
    )
print("知识库准备就绪！")
# 1. 本地的执行函数
def search_knowledge(query):
    # 去向量库里搜
    results = collection.query(query_texts=[query], n_results=2)
    # 把搜到的文档拼起来返回
    return "\n".join(results['documents'][0])

# 2. 给 AI 的菜单
tools = [
    {
        "type": "function",
        "function": {
            "name": "search_knowledge",
            "description": "当用户询问关于公司、老板、内部规定的私人问题时，检索本地知识库",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "用于搜索的关键词或句子"}
                },
                "required": ["query"]
            }
        }
    }
]
def chat_with_agent(user_input):
    messages = [{"role": "user", "content": user_input}]
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    
    # 第一次请求
    data = {"model": "deepseek-chat", "messages": messages, "tools": tools}
    response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
    message = response.json()["choices"][0]["message"]
    
    if message.get("tool_calls"):
        print("  [系统: 检测到 AI 准备调用工具!]")
        messages.append(message)
        
        for tool_call in message["tool_calls"]:
            function_name = tool_call["function"]["name"]
            args = json.loads(tool_call["function"]["arguments"])
            
            print(f"  [执行工具: {function_name}，参数: {args}]")
            
            # 只有这一个工具
            if function_name == "search_knowledge":
                result = search_knowledge(args["query"])
                
            print(f"  [工具返回结果: {result[:50]}...]") # 截断一下打印，免得刷屏
            
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": result
            })
            
        # 第二次请求：让 AI 看着搜出来的结果回答
        data = {"model": "deepseek-chat", "messages": messages}
        final_response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
        print(f"🤖 AI: {final_response.json()['choices'][0]['message']['content']}")
    else:
        print(f"🤖 AI: {message['content']}")
while True:
    user_input = input("\n你: ")
    if user_input == "quit": break
    chat_with_agent(user_input)