from typing import AsyncGenerator, Any
import json
from openai import OpenAI
from langchain_tavily import TavilySearch
from config import settings
from loguru import logger

class ChatAgent:
    """OpenAI-backed chat agent with streaming support and web search capability."""

    def __init__(self) -> None:
        self.system_prompt: str = settings.SYSTEM_PROMPT
        self.model_name: str = settings.OPENAI_MODEL
        self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        # Initialize Tavily Search Tool
        self.tavily_search = TavilySearch(
            max_results=1,
            topic="general",
        )
        
        # Define weather-focused tools for OpenAI
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_temperature",
                    "description": "Tìm nhiệt độ hiện tại theo địa điểm (city/country, toạ độ).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "location": {
                                "type": "string",
                                "description": "Địa điểm cần tra cứu (ví dụ: 'Hà Nội', 'Ho Chi Minh City, Vietnam', '40.7128,-74.0060').",
                            }
                        },
                        "required": ["location"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_humidity",
                    "description": "Tìm độ ẩm hiện tại theo địa điểm.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "location": {
                                "type": "string",
                                "description": "Địa điểm cần tra cứu (ví dụ: 'Đà Nẵng', 'Tokyo, Japan').",
                            }
                        },
                        "required": ["location"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_precipitation",
                    "description": "Tìm lượng mưa hiện tại hoặc dự báo ngắn hạn theo địa điểm.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "location": {
                                "type": "string",
                                "description": "Địa điểm cần tra cứu (ví dụ: 'Huế', 'Paris, France').",
                            }
                        },
                        "required": ["location"],
                    },
                },
            },
        ]
        self.messages = [{"role": "system", "content": self.system_prompt}]

    async def _execute_tool(self, tool_name: str, tool_args: dict) -> str:
        """Execute a tool call and return the result."""
        try:
            location = (tool_args.get("location") or "").strip()
        except Exception:
            location = ""

        try:
            if tool_name == "get_temperature":
                if not location:
                    return "Missing required parameter: location"
                query = f"current temperature in {location} in Celsius weather"
            elif tool_name == "get_humidity":
                if not location:
                    return "Missing required parameter: location"
                query = f"current humidity in {location} relative humidity weather"
            elif tool_name == "get_precipitation":
                if not location:
                    return "Missing required parameter: location"
                query = f"current precipitation in {location} rainfall mm weather"
            else:
                return "Unknown tool"

            results = await self.tavily_search.ainvoke({"query": query})
            return results if isinstance(results, str) else json.dumps(results)
        except Exception as e:
            return f"Search error: {str(e)}"

    async def stream_response(self, user_message: str) -> AsyncGenerator[dict[str, Any], None]:
        """Generate a streaming response with tool support.
        
        Yields dict items with structure:
        - {"type": "message", "content": str} for text chunks
        - {"type": "tool_call", "tool_name": str, "args": dict} for tool calls
        """
        user_message = user_message.strip()
        logger.info(f"User message: {user_message}")
        self.messages.append({"role": "user", "content": user_message})

        count = 0
        while True:
            logger.info(f"Turn {count+1}")
            # First call: check if tool is needed (non-streaming)
            stream = self._client.chat.completions.create(
                model=self.model_name,
                messages=self.messages,
                tools=self.tools,
                stream=True
            )

            response = ""
            # Aggregate tool calls into plain dicts to keep messages JSON-serializable
            final_tool_calls = {}
            for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    yield {
                        "type": "message",
                        "content": chunk.choices[0].delta.content
                    }
                    response += chunk.choices[0].delta.content
                for tool_call in chunk.choices[0].delta.tool_calls or []:
                    index = tool_call.index
                    if index not in final_tool_calls:
                        # Create a plain dict structure compatible with chat.completions messages
                        final_tool_calls[index] = {
                            "id": tool_call.id,
                            "type": "function",
                            "function": {
                                "name": tool_call.function.name,
                                "arguments": "",
                            },
                        }
                    # Append streamed argument chunks
                    final_tool_calls[index]["function"]["arguments"] += tool_call.function.arguments or ""
                    
            self.messages.append({
                "role": "assistant",
                "content": response,
                # Convert mapping to list as required by the API
                "tool_calls": list(final_tool_calls.values()) if final_tool_calls else None,
            })
            logger.info(f"Content response: {response}")
            
            # If tool calls are present, execute them
            if final_tool_calls:
                for tool_call in list(final_tool_calls.values()):
                    tool_name = tool_call["function"]["name"]
                    tool_args = json.loads(tool_call["function"]["arguments"] or "{}")
                    # Notify about tool call
                    yield {
                        "type": "tool_call",
                        "tool_name": tool_name,
                        "args": tool_args
                    }
                    logger.info(f"Tool name: {tool_name}")
                    logger.info(f"Tool args: {tool_args}")
                    
                    # Execute the tool
                    tool_result = await self._execute_tool(tool_name, tool_args)
                    if not isinstance(tool_result, str):
                        try:
                            tool_result = json.dumps(tool_result)
                        except Exception:
                            tool_result = str(tool_result)
                    # logger.info(f"Tool result: {tool_result}")
                    
                    # Add tool response to messages
                    self.messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "content": tool_result,
                    })
            else:
                break
                
            count += 1

chat_agent = ChatAgent()