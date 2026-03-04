import json
import os
import httpx
from dotenv import load_dotenv
from typing import Any
from mcp.server.fastmcp import FastMCP

load_dotenv()

#初始化MCP服务器
mcp=FastMCP("WeatherServer")

#填入配置
OPENWEATHER_API_BASE = "https://api.openweathermap.org/data/2.5/weather"
API_KEY = os.getenv("WEATHER_API_KEY")  # 从环境变量中读取API_KEY
USER_AGENT = "weather-app/1.0"

async def fetch_weather(city: str) -> dict[str, Any]:
    """从 OpenWeather API 获取天气信息。
    :param city: 城市名称（需使用英文，如 Beijing）
    :return: 天气数据字典；若出错返回包含 error 信息的字典"""
    params = {
        "q": city,
        "appid": API_KEY,
        "units": "metric",
        "lang": "zh_cn"
    }
    headers={
        "User-Agent": USER_AGENT
    }
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(OPENWEATHER_API_BASE, 
            params=params, 
            headers=headers,
            timeout=30.0)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            return {"error": f"HTTP错误 {e.response.status_code}"}
        except Exception as e:
            return {"error": f"请求错误: {str(e)}"}


def format_weather(data:dict[str,Any] | str)->str:
    """格式化天气数据为易读文本。
    :param data: 从 OpenWeather API 返回的天气数据字典或json字符串
    :return: 格式化后的天气信息字符串"""
    #如果传入的是json字符串，先解析为字典
    if isinstance(data,str):
        try:
            data=json.loads(data)
        except json.JSONDecodeError:
            return "错误：无效的JSON字符串"
    #如果包含错误信息，直接返回
    if "error" in data:
        return f"错误：{data["error"]}"
    # 提取数据时做容错处理
    city = data.get("name", "未知")
    country = data.get("sys", {}).get("country", "未知")
    temp = data.get("main", {}).get("temp", "N/A")
    humidity = data.get("main", {}).get("humidity", "N/A")
    wind_speed = data.get("wind", {}).get("speed", "N/A")
    # weather 可能为空列表，因此用 [0] 前先提供默认字典
    weather_list = data.get("weather", [{}])
    description = weather_list[0].get("description", "未知")

    return (
        f"🌍 {city}, {country}\n"
        f"🌡 温度: {temp}°C\n"
        f"💧 湿度: {humidity}%\n"
        f"🌬 风速: {wind_speed} m/s\n"
        f"🌤 天气: {description}\n"
    )


@mcp.tool()
async def query_weather(city: str) -> str:
    """查询指定城市的天气信息。
    :param city: 城市名称（需使用英文，如 Beijing）
    :return: 天气信息字符串"""
    data = await fetch_weather(city)
    return format_weather(data)

if __name__ == "__main__":
    mcp.run(transport="stdio")
