import asyncio
import os
import json
import sys
from typing import Optional
from contextlib import AsyncExitStack
from openai import OpenAI
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


load_dotenv()

class MCPWeatherClient:
    def __init__(self):
        """初始化 MCP 客户端"""
        self.exit_stack = AsyncExitStack()
        # 从环境变量读取配置
        self.openai_api_key = os.getenv("OPENAI_API_KEY")  # 读取 OpenAI API Key
        self.base_url = os.getenv("BASE_URL")  # 读取 BASE URL
        self.model = os.getenv("MODEL")  # 读取模型名称

        self.client = OpenAI(
            api_key=self.openai_api_key,
            base_url=self.base_url,
        )
        # 初始化 MCP 会话
        self.session : Optional[ClientSession] = None

    async def connect_to_server(self,server_script_path: str):
        """连接到 MCP 服务器并列出所有可用的工具"""
        #检查服务器脚本路径是否存在
        if not os.path.exists(server_script_path):
            raise FileNotFoundError(f"服务器脚本路径不存在: {server_script_path}")
        #检查服务器脚本类型是否为 Python 脚本
        is_python=server_script_path.endswith(".py")
        is_js=server_script_path.endswith(".js")
        if not (is_python or is_js):
            raise ValueError(f"服务器脚本类型错误: {server_script_path}")
        #根据脚本类型选择执行命令
        command="python" if is_python else "node"

        # 构建 MCP 服务器参数
        server_params = StdioServerParameters(
                command=command, 
                args=[server_script_path],
                env=None
            )
        print(f"server_params: {server_params}\n")  
        #启动MCP服务并建立通信
        stdio_transport = await self.exit_stack.enter_async_context(
                stdio_client(server_params)
            )
        self.stdio,self.write=stdio_transport
        self.session = await self.exit_stack.enter_async_context(
                ClientSession(
                    self.stdio,
                    self.write)
            )
        await self.session.initialize()
        print("MCP 会话初始化完成")

            #列出MCPserver上所有可用的工具
        response=await self.session.list_tools()
        tools=response.tools
        print("已连接到MCPserver，可用的工具:",[tool.name for tool in tools])
        
    async def process_query(self,query: str)->str:
            """使用大模型处理查询并调用可用的MCP工具(funtion calling过程，大模型应该具有识别可调用工具的能力)"""
            message=[{"role":"user","content":query}]

            #host把MCP工具翻译为OpenAI可用的function calling格式
            response=await self.session.list_tools()
            available_tools=[{
                "type":"function",
                "function":{
                    "name":tool.name,
                    "description":tool.description,
                    "parameters":tool.inputSchema,
                }
            } for tool in response.tools]
            print("大模型可用的工具列表:",available_tools)

            #调用OPENAI API的function calling请求
            #传入模型、对话历史消息列表和可用工具列表，请求大模型生成函数调用响应
            response=self.client.chat.completions.create(
                model=self.model,
                messages=message,
                tools=available_tools
            )
            #打印API返回的原始响应
            print("API原始响应:",response)

            #处理返回的内容
            #调用工具则解析函数调用参数
            #不调用则直接返回内容
            content=response.choices[0]
            print("API返回内容:",content)
            if content.finish_reason=="tool_calls":
                #需要调用函数，则解析函数调用参数
                tool_call=content.message.tool_calls[0]
                function_name=tool_call.function.name#获取函数名
                function_args=json.loads(tool_call.function.arguments)#解析函数参数
                
                #执行工具
                result=await self.session.call_tool(
                    function_name,
                    function_args
                )
                print(f"调用函数 {function_name} 参数是:",function_args)
                print(f"返回结果是:",result.content[0].text)

                #将函数执行结果添加到消息中
                message.append(content.message.model_dump())
                message.append({
                    "role":"tool",
                    "content":result.content[0].text,
                    "tool_call_id":tool_call.id,
                })
                print("添加函数调用结果到消息发送给大模型:",message)

                #将结果返回给大模型生成最终响应
                response=self.client.chat.completions.create(
                    model=self.model,
                    messages=message,
                    #tools=available_tools # 不传入tools参数，因为已经调用过函数
                )
                return response.choices[0].message.content
            else:
                return content.message.content
        
    async def chat_loop(self):
            """运行交互式聊天循环"""
            print("欢迎使用🤖天气助手！输入'exit'或'quit'退出")
            while True:
                try:
                    query=input("用户: ").strip()
                    if query.lower() in ["exit","quit"]:
                        break
                    response=await self.process_query(query)
                    print("助手:",response)
                except Exception as e:
                    print(f"处理查询时出错: {e}")
        
    async def cleanup(self):
            """清理资源"""
            await self.exit_stack.aclose()        
    
async def main():
    """主函数   """
    if len(sys.argv)<2:
        print("使用方法: python client.py <MCPserver脚本路径> ")
        sys.exit(1)
    client=MCPWeatherClient()
    try:
        await client.connect_to_server(sys.argv[1]) # 第一个参数是连接到MCPserver
        await client.chat_loop()
    finally:
        await client.cleanup()

if __name__=="__main__":
    asyncio.run(main())

