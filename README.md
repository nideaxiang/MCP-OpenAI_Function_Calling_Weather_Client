

# MCP + OpenAI Function Calling Weather Client

一个用于学习 **MCP（Model Context Protocol）** 与 **OpenAI Function Calling** 底层机制的数据流示例项目。

本项目实现了：

* 使用 `stdio` 启动 MCP Server
* 自动读取 MCP Server 提供的工具列表
* 将 MCP 工具动态转换为 OpenAI function calling 格式
* 让大模型自动决定是否调用工具
* 执行 MCP 工具
* 将工具执行结果回传给大模型生成最终回答

---

## 🧠 项目目标

本项目的核心目的不是“天气查询”，而是用于学习：

* OpenAI Function Calling 的完整调用链
* MCP 协议的客户端通信机制
* JSON-RPC over stdio 的底层通信方式
* LLM 决策层与工具执行层的分离架构

---

# 🏗 系统架构

```
用户
  │
  ▼
MCPWeatherClient（客户端）/host
  │
  ├──────────────► OpenAI 大模型（决策）
  │
  └──────────────► MCP Server（执行）
```

---

## 🔁 数据流流程

完整调用流程如下：

1. 用户输入问题
2. 客户端向 MCP Server 请求可用工具列表
3. 将 MCP 工具转换为 OpenAI function calling 格式
4. 向大模型发送：

   * 用户问题
   * 可用工具描述
5. 大模型判断：

   * 是否需要调用工具？
   * 调用哪个工具？
   * 参数是什么？
6. 如果需要调用：

   * 客户端调用 MCP Server 的 tool
   * 获取执行结果
7. 将 tool 执行结果再次发送给大模型
8. 大模型生成最终自然语言回答
9. 返回给用户

---

# 📂 项目结构

```
.
├── client.py              # MCP 客户端主程序
├── mcp_weather_server.py      # 示例 MCP Server（需自行实现）
├── .env                   # 环境变量配置
└── README.md
```

---

# ⚙️ 环境准备

## 1️⃣ 安装依赖

```bash

```
1. 在项目目录下 "uv init xxx"创建一个新服务
2. cd 进入目录下
3. uv add mcp httpx openai #添加必要依赖
4. .venv\Scripts\activate.bat #激活虚拟环境
---

## 2️⃣ 配置环境变量

创建 `.env` 文件并填入你自己的key

```
OPENAI_API_KEY=your_api_key
BASE_URL=https://api.openai.com/v1
MODEL=gpt-4o-mini或者其他模型
```

---

# 🚀 运行方式

```bash
python client.py mcp_weather_server.py
```

运行后：

```
欢迎使用 🤖 天气助手！
用户: 纽约明天的天气如何？
```

---

# 改进：对于不调用tool的处理逻辑进行完善
<img width="924" height="412" alt="image" src="https://github.com/user-attachments/assets/583807fe-06b2-42c4-9c26-1caf8f35dc64" />
修改后：
<img width="937" height="90" alt="image" src="https://github.com/user-attachments/assets/4e308034-ad1e-4a1f-a034-73e29206b462" />



# 🔬 技术原理解析

## 1️⃣ MCP 协议层

使用：

```
StdioServerParameters
ClientSession
```

本质是：

> 使用 JSON-RPC 通过 stdin/stdout 与 MCP Server 通信

---

## 2️⃣ Function Calling 层

模型调用流程：

```
assistant → tool_calls
tool → 返回结果
assistant → 生成最终回答
```

必须严格按照 OpenAI 规定的消息顺序，否则会触发：

```
invalid_request_error
messages with role "tool" must be a response to a preceding message with "tool_calls"
```

---

## 3️⃣ 架构分层思想

本项目清晰地体现了三层结构：

### 🧠 LLM（决策层）

* 判断是否调用工具
* 生成函数参数
* 组织最终回答

### ⚙ MCP Server（执行层）

* 真正执行代码逻辑
* 调用 API / 数据库 / 本地文件

### 🔗 Client（桥接层）

* 将 MCP 工具暴露给大模型
* 执行模型生成的 tool_call
* 维护对话消息格式

---

# 🆚 与传统 Agent 框架对比

| 方案                  | 谁负责调度    | 是否自动循环 | 工具在哪里     |
| ------------------- | -------- | ------ | --------- |
| 原生 Function Calling | 你自己      | 否      | 本地函数      |
| LangChain Agent     | Agent 框架 | 是      | Tool 对象   |
| MCP                 | LLM 决策   | 否      | 独立 Server |

本项目属于：

> 原生 Function Calling + MCP 执行层 的标准实现

---

# 📌 适合学习的知识点

* OpenAI Function Calling 协议
* MCP Model Context Protocol
* JSON-RPC
* LLM Tool Routing
* LLM 与工具解耦架构
* Agent 系统底层实现逻辑

---


# 🎯 学习价值

这个项目可以帮助你真正理解：

* LLM 不是执行器，而是推理引擎
* Tool schema 本质上是 Prompt
* MCP 解决的是 Server 与 Host 的协议问题
* Function Calling 解决的是模型如何调用函数

---

# 📖 参考

* OpenAI Function Calling 文档
* MCP 官方文档
* JSON-RPC 2.0 规范
* deepseek技术社区：https://deepseek.csdn.net/67e383ff45a25f3de59f7bb0.html
* 感谢原作者：https://github.com/a-persimmons/mcp-client-for-weather-example?tab=readme-ov-file

---

# ⭐ 适合人群

* 学习 LLM Agent 原理的开发者
* 准备 RAG / Agent 面试的工程师
* 想理解 MCP 协议的人
* 想构建多工具系统的人


