# 使用官方的 Python 3.12 轻量级基础镜像
FROM docker.1ms.run/library/python:3.12-slim

# 设置容器内的工作目录
WORKDIR /app

# 复制依赖清单并安装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 复制当前目录下所有代码到容器中
COPY . .

# 暴露端口
EXPOSE 8000

# 启动服务
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]