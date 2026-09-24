import asyncio
from typing import Any
from fastmcp import Client


class MCPClient:
    """Клиент для взаимодействия с MCP-сервером."""

    def __init__(self, url: str):
        self.url = url
        self.client = Client(url)

    async def list_tools(self) -> list[dict[str, Any]]:
        """Получить список доступных инструментов (tools)."""
        async with self.client:
            tools = await self.client.list_tools()

            # в разных версиях fastmcp это либо .tools, либо сразу список
            items = getattr(tools, "tools", tools)

            result = []
            for tool in items:
                # MCP SDK v2: input_schema, старые версии: inputSchema
                input_schema = getattr(tool, "input_schema", None)
                if input_schema is None:
                    input_schema = getattr(tool, "inputSchema", None)

                output_schema = getattr(tool, "output_schema", None)
                if output_schema is None:
                    output_schema = getattr(tool, "output_schema", None)

                result.append(
                    {
                        "name": tool.name,
                        "description": getattr(tool, "description", None),
                        "input_schema": input_schema,
                        "output_schema": output_schema
                    }
                )
            return result

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        """Вызвать инструмент по имени с аргументами."""
        async with self.client:
            result = await self.client.call_tool(name, arguments or {})
            return result


async def main():
    client = MCPClient("http://localhost:8022/mcp")

    # Получение списка инструментов
    tools = await client.list_tools()
    print("Доступные инструменты:")
    for tool in tools:
        print(f"  - {tool['name']}: {tool['description']}")

    # Вызов инструмента
    result = await client.call_tool("weather", {"city": "Москва"})
    print("Результат:", result.data)


if __name__ == "__main__":
    asyncio.run(main())