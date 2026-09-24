import json
from typing import Any, Dict, List, Optional

import requests

from src.api.llm.base import BaseLLMProvider, LLMResponse
from src.api.mcp.mcp_http_client import MCPClient
from src.config import OLLAMA_URL


class OllamaProvider(BaseLLMProvider):
    """Провайдер для работы с Ollama API (с поддержкой MCP tools)."""

    def __init__(self, max_tool_iterations: int = 5):
        super().__init__("Ollama")
        self.base_url = OLLAMA_URL
        self.generate_url = f"{self.base_url}/api/chat"
        self.embed_url = f"{self.base_url}/api/embeddings"

        # сколько раз максимум гоняем цикл tool-calling
        self.max_tool_iterations = max_tool_iterations

    # ------------------------------------------------------------------ #
    #  Публичный API
    # ------------------------------------------------------------------ #

    async def generate(
        self,
        prompt: str,
        model: str,
        history: List[Dict[str, str]] = None,
        context: str = "",
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 500,
        mcp_tools: Optional[List[str]] = None,
        **kwargs,
    ) -> LLMResponse:
        """Генерация ответа от Ollama.

        Если ``mcp_tools`` — непустой список URL'ов MCP-серверов,
        включается режим tool-calling.
        """

        if mcp_tools:
            return await self._generate_with_tools(
                    prompt=prompt,
                    model=model,
                    history=history,
                    context=context,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    mcp_urls=mcp_tools,
                    **kwargs,
                )


        return self._single_call(
            prompt=prompt,
            model=model,
            history=history,
            context=context,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )

    def get_embeddings(
        self,
        texts: str,
        vector_size: int = 768,
        text_type: str = "doc",
        model: Optional[str] = None,
    ) -> List[float]:
        """Получение эмбеддинга от Ollama."""

        payload = {
            "model": model,
            "input": texts,
            "dimensions": vector_size,
        }

        response = requests.post(self.embed_url, json=payload)
        response.raise_for_status()
        data = response.json()

        return data.get("embedding", [])

    # ------------------------------------------------------------------ #
    #  MCP: сбор tools и цикл вызова
    # ------------------------------------------------------------------ #

    async def _collect_tools(
        self, mcp_urls: List[str]
    ) -> tuple[Dict[str, MCPClient], List[Dict[str, Any]]]:
        """Создаёт MCPClient'ов и собирает описания tools со всех серверов."""

        clients: Dict[str, MCPClient] = {}
        tools: List[Dict[str, Any]] = []
        seen_names: set[str] = set()

        for url in mcp_urls:
            if url in clients:
                continue

            client = MCPClient(url)
            clients[url] = client

            try:
                server_tools = await client.list_tools()
            except Exception as e:  # noqa: BLE001
                print(f"[MCP] Не удалось получить tools с {url}: {e}")
                continue

            for tool in server_tools:
                name = tool.get("name")
                if not name:
                    continue

                # разрешаем коллизии имён между серверами
                if name in seen_names:
                    slug = url.rstrip("/").rsplit("/", 1)[-1] or "server"
                    name = f"{slug}__{name}"
                seen_names.add(name)

                tools.append(
                    {
                        "name": name,
                        "description": tool.get("description"),
                        "input_schema": tool.get("input_schema"),
                        "server_url": url,
                        "output_schema": tool.get("output_schema"),
                        "original_name": tool.get("name"),
                    }
                )

        return clients, tools

    async def _generate_with_tools(
        self,
        prompt: str,
        model: str,
        history: List[Dict[str, str]] = None,
        context: str = "",
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 500,
        mcp_urls: List[str] = None,
        **kwargs,
    ) -> LLMResponse:

        clients, tools = await self._collect_tools(mcp_urls or [])

        # если ни одного tool собрать не удалось — откатываемся на обычный вызов
        if not tools:
            return self._single_call(
                prompt=prompt,
                model=model,
                history=history,
                context=context,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )

        # карта: имя (как видит LLM) -> (client, original_name)
        tool_index: Dict[str, tuple[MCPClient, str]] = {}
        for t in tools:
            tool_index[t["name"]] = (clients[t["server_url"]], t["original_name"])

        # системный промпт с описанием tools
        base_system = self._build_prompt(system_prompt, context)
        full_system_prompt = self._build_system_prompt_with_tools(base_system, tools)

        working_history: List[Dict[str, str]] = list(history) if history else []
        working_history.append({"role": "user", "content": prompt})

        total_tokens = 0
        last_raw: Dict[str, Any] = {}

        for _ in range(self.max_tool_iterations):
            response = self._single_call(
                prompt="",
                model=model,
                history=working_history,
                context="",
                system_prompt="",
                temperature=temperature,
                max_tokens=max_tokens,
                override_system_prompt=full_system_prompt,
                **kwargs,
            )
            total_tokens += response.tokens_used
            last_raw = response.raw_response or {}
            answer_text = response.text.strip()
            print(answer_text)
            tool_call = self._try_parse_tool_call(answer_text)
            if tool_call is None:
                # обычный ответ — выходим
                return LLMResponse(
                    text=answer_text,
                    tokens_used=total_tokens,
                    model=model,
                    raw_response=last_raw,
                )

            # выполняем tool на нужном сервере
            call_name = tool_call["name"]
            if call_name not in tool_index:
                tool_result: Any = {"error": f"Неизвестный инструмент: {call_name}"}
            else:
                client, original_name = tool_index[call_name]
                try:
                    tool_result = await client.call_tool(
                        original_name, tool_call.get("arguments", {})
                    )
                except Exception as e:  # noqa: BLE001
                    tool_result = {"error": str(e)}

            # добавляем ответ ассистента и результат tool в историю
            working_history.append({"role": "assistant", "content": answer_text})
            working_history.append(
                {
                    "role": "user",
                    "content": (
                        f"Результат вызова инструмента `{call_name}`:\n"
                        f"{json.dumps(tool_result, ensure_ascii=False, default=str)}\n"
                        "Теперь дай финальный ответ пользователю."
                    ),
                }
            )

        return LLMResponse(
            text="Не удалось завершить вызов инструментов за отведённое число шагов.",
            tokens_used=total_tokens,
            model=model,
            raw_response=last_raw,
        )

    # ------------------------------------------------------------------ #
    #  Вспомогательное
    # ------------------------------------------------------------------ #

    def _build_system_prompt_with_tools(
        self, base_prompt: str, tools: List[Dict[str, Any]]
    ) -> str:
        if not tools:
            return base_prompt

        public_tools = [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["input_schema"],
            }
            for t in tools
        ]
        tools_desc = json.dumps(public_tools, ensure_ascii=False, indent=2)

        return (
            f"{base_prompt}\n\n"
            "Ты можешь вызывать инструменты (tools) для получения данных.\n"
            "Если тебе нужно вызвать инструмент — верни ТОЛЬКО JSON в формате:\n"
            '{"tool_call": {"name": "<имя>", "arguments": { ... }}}\n'
            "Если инструмент не нужен — отвечай обычным текстом.\n"
            f"Доступные инструменты:\n{tools_desc}\n"
        )

    @staticmethod
    def _try_parse_tool_call(text: str) -> Optional[Dict[str, Any]]:
        """Пытаемся распарсить JSON с tool_call из ответа модели."""
        text = text.strip()
        # снимаем markdown-обёртку ```json ... ```
        if text.startswith("```"):
            text = text.strip("`")
            if text.startswith("json"):
                text = text[4:].strip()

        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1:
            return None

        try:
            data = json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None

        tool_call = data.get("tool_call")
        if isinstance(tool_call, dict) and "name" in tool_call:
            return tool_call
        return None

    def _single_call(
        self,
        prompt: str,
        model: str,
        history: List[Dict[str, str]] = None,
        context: str = "",
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 500,
        override_system_prompt: Optional[str] = None,
        **kwargs,
    ) -> LLMResponse:
        """Один вызов Ollama. Используется и в обычном режиме, и в tool-цикле."""

        full_prompt = override_system_prompt or self._build_prompt(
            system_prompt, context
        )

        # system-сообщение ставим первым, затем историю
        full_history: List[Dict[str, str]] = []
        if full_prompt:
            full_history.append({"role": "system", "content": full_prompt})

        if history:
            full_history.extend(history)
        elif prompt:
            full_history.append({"role": "user", "content": prompt})

        payload = {
            "model": model,
            "stream": False,
            "messages": full_history,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
            **kwargs,
        }

        response = requests.post(self.generate_url, json=payload)
        response.raise_for_status()
        data = response.json()

        return LLMResponse(
            text=data.get("message", {}).get("content", ""),
            tokens_used=data.get("eval_count", 0),
            model=model,
            raw_response=data,
        )