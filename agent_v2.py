import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("DEEPSEEK_API_KEY")

# 工具1：查天气（调用真实的外部 API）
def get_weather(city):
    try:
        url = f"https://wttr.in/{city}?format=3"
        response = requests.get(url, timeout=5)
        return response.text.strip()
    except Exception as e:
        return f"查询失败：{e}"

# 工具2：计算器
def add_numbers(a, b):
    return str(a + b)
def ask_ai_with_tools(question):
    system_prompt = """
你是一个智能助手。你可以使用以下工具：
1. 工具名：get_weather，参数：city (城市名，拼音或英文)。用途：获取该城市当前天气。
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
print("🤖 智能管家已上线（输入 quit 退出）")

while True:
    user_input = input("\n你: ")
    if user_input.lower() == "quit":
        print("再见！")
        break
    ai_decision = ask_ai_with_tools(user_input)

    try:
        clean_json = ai_decision.replace("```json", "").replace("```", "").strip()
        action = json.loads(clean_json)
        
        if action["tool"] == "get_weather":
            city = action["params"]["city"]
            print(f"  [系统: 正在调用天气 API 查询 {city}...]")
            tool_result = get_weather(city)
            
        elif action["tool"] == "add":
            a = action["params"]["a"]
            b = action["params"]["b"]
            print(f"  [系统: 正在计算 {a} + {b}...]")
            tool_result = add_numbers(a, b)
        else:
            tool_result = "没有找到这个工具。"

        print(f"  [工具返回: {tool_result}]")

        #把结果交还给 AI 做总结
        final_prompt = f"用户问：{user_input}。你调用了工具，工具返回的结果是：{tool_result}。请结合结果用自然语言回答用户。"
        headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
        data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": final_prompt}]}
        final_response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
        
        print(f"🤖 AI: {final_response.json()['choices'][0]['message']['content']}")

    except json.JSONDecodeError:
        # 没有调用工具，直接回答
        print(f"🤖 AI: {ai_decision}")