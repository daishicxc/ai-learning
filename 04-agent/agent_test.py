import datetime
import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("DEEPSEEK_API_KEY")
# 工具1：获取当前时间
def get_current_time():
    now = datetime.datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S")
# 工具2：做个简单的加法
def add_numbers(a, b):
    return str(a + b)
def ask_ai_with_tools(question):
    system_prompt = """
你是一个智能助手。你可以使用以下工具：
1. 工具名：get_time，参数：无。用途：获取当前时间。
2. 工具名：add，参数：a, b (两个数字)。用途：计算两个数字的和。

如果你觉得用户的问题需要调用工具，请**只输出**如下格式的 JSON，不要输出任何其他解释文字：
{"tool": "工具名", "params": {"参数1": 值, "参数2": 值}}

如果你不需要调用工具，直接用常识回答。
"""
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    data = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question}
        ]
    }
    
    response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
    return response.json()["choices"][0]["message"]["content"]
user_input = input("你想问什么？(比如：现在几点？或者 计算 35+45) : ")

ai_decision = ask_ai_with_tools(user_input)
print(f"\n[AI 的思考过程]: {ai_decision}")
try:
    # 有时候 AI 会带 markdown 代码块，清理一下
    clean_json = ai_decision.replace("```json", "").replace("```", "").strip()
    action = json.loads(clean_json)
    
    if action["tool"] == "get_time":
        tool_result = get_current_time()
        print(f"[本地执行工具]: 获取时间是 {tool_result}")
        
    elif action["tool"] == "add":
        a = action["params"]["a"]
        b = action["params"]["b"]
        tool_result = add_numbers(a, b)
        print(f"[本地执行工具]: 计算结果 {a} + {b} = {tool_result}")

    final_prompt = f"用户问：{user_input}。你调用了工具，工具返回的结果是：{tool_result}。请把这个结果用自然语言回答给用户。"
    
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": final_prompt}]}
    final_response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
    
    print("\n🤖 最终回答：", final_response.json()["choices"][0]["message"]["content"])

except json.JSONDecodeError:
    print("\n🤖 最终回答（未调用工具）：", ai_decision)