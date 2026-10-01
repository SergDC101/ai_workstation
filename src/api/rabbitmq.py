# rabbitmq.py
import json
import asyncio
import logging
from typing import Optional, Dict, Any, Callable, Awaitable
from enum import Enum

import aio_pika
from aio_pika import Message, DeliveryMode, ExchangeType
from aio_pika.abc import (
    AbstractRobustConnection,
    AbstractRobustChannel,
    AbstractRobustQueue,
    AbstractIncomingMessage,
)

from src.config import QueueName, QUEUE_CONFIG, RABBITMQ_USERNAME, RABBITMQ_PASSWORD, RABBITMQ_HOST, RABBITMQ_PORT

logger = logging.getLogger(__name__)


class RabbitMQManager:
    """
    Менеджер для работы с RabbitMQ с автоматическим polling каждую секунду.
    Поддерживает 3 зарегламентированные очереди:
    - client_to_ai: сообщения от клиента к ИИ
    - ai_to_client: ответы от ИИ к клиенту
    - document_processing: обработка документов
    """

    def __init__(
            self,
            prefetch_count: int = 10,
            reconnect_interval: int = 5,
            poll_interval: float = 1.0,  # интервал опроса в секундах
    ):
        self.amqp_url = f"amqp://{RABBITMQ_USERNAME}:{RABBITMQ_PASSWORD}@{RABBITMQ_HOST}:{RABBITMQ_PORT}"
        self.prefetch_count = prefetch_count
        self.reconnect_interval = reconnect_interval
        self.poll_interval = poll_interval

        self._connection: Optional[AbstractRobustConnection] = None
        self._channel: Optional[AbstractRobustChannel] = None
        self._queues: Dict[str, AbstractRobustQueue] = {}
        self._lock = asyncio.Lock()

        # Polling-задачи: queue_name -> asyncio.Task
        self._poll_tasks: Dict[str, asyncio.Task] = {}
        # Обработчики: queue_name -> callback
        self._handlers: Dict[str, Callable] = {}
        # Флаг остановки
        self._stopping = False

    # ==================== ПОДКЛЮЧЕНИЕ ====================

    async def connect(self) -> None:
        """Установка соединения с RabbitMQ"""
        async with self._lock:
            if self._connection and not self._connection.is_closed:
                return

            try:
                self._connection = await aio_pika.connect_robust(
                    self.amqp_url,
                    reconnect_interval=self.reconnect_interval,
                )

                self._channel = await self._connection.channel()
                await self._channel.set_qos(prefetch_count=self.prefetch_count)

                await self._declare_queues()
                logger.info("Успешное подключение к RabbitMQ")

            except Exception as e:
                logger.error(f"Ошибка подключения к RabbitMQ: {e}")
                raise

    async def _declare_queues(self) -> None:
        """Объявление всех очередей и DLX"""
        dlx = await self._channel.declare_exchange(
            "dlx",
            ExchangeType.DIRECT,
            durable=True,
        )

        # DLQ
        for queue_name in QueueName:
            dlq_name = f"{queue_name.value}_dead"
            dlq = await self._channel.declare_queue(dlq_name, durable=True)
            await dlq.bind(dlx, routing_key=dlq_name)

        for queue_name in QueueName:
            config = QUEUE_CONFIG.get(queue_name, {})
            queue = await self._channel.declare_queue(
                queue_name.value,
                durable=config.get("durable", True),
                arguments=config.get("arguments", {}),
            )
            self._queues[queue_name.value] = queue
            logger.info(f"Очередь '{queue_name.value}' объявлена")

    async def disconnect(self) -> None:
        """Закрытие соединения и остановка polling"""
        self._stopping = True

        # Останавливаем все polling-задачи
        for queue_name, task in self._poll_tasks.items():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        self._poll_tasks.clear()
        self._handlers.clear()

        async with self._lock:
            try:
                if self._channel and not self._channel.is_closed:
                    await self._channel.close()
                if self._connection and not self._connection.is_closed:
                    await self._connection.close()

                self._queues.clear()
                logger.info("Соединение с RabbitMQ закрыто")
            except Exception as e:
                logger.error(f"Ошибка при закрытии соединения: {e}")

    async def _ensure_connection(self) -> None:
        """Проверка и восстановление соединения"""
        if not self._connection or self._connection.is_closed:
            await self.connect()

    # ==================== ОТПРАВКА ====================

    async def publish(
            self,
            queue_name: str,
            message: Dict[str, Any],
            priority: int = 0,
            expiration: Optional[int] = None,
            correlation_id: Optional[str] = None,
            reply_to: Optional[str] = None,
            headers: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Отправка сообщения в очередь"""
        await self._ensure_connection()

        # if queue_name not in self._queues:
        #     raise ValueError(f"Очередь '{queue_name}' не зарегистрирована")

        try:
            body = json.dumps(message, ensure_ascii=False, default=str).encode("utf-8")

            msg = Message(
                body=body,
                delivery_mode=DeliveryMode.PERSISTENT,
                priority=priority,
                expiration=expiration,
                correlation_id=correlation_id,
                reply_to=reply_to,
                headers=headers or {},
                content_type="application/json",
                content_encoding="utf-8",
            )

            await self._channel.default_exchange.publish(
                msg,
                routing_key=queue_name,
            )

            logger.debug(f"Сообщение отправлено в '{queue_name}'")
            return True

        except Exception as e:
            logger.error(f"Ошибка отправки в '{queue_name}': {e}")
            return False

    async def publish_raw(
            self,
            routing_key: str,
            message: Dict[str, Any],
            correlation_id: Optional[str] = None,
            reply_to: Optional[str] = None,
            headers: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Публикация по произвольному routing_key (например, в очередь ответов клиента).
        Не требует, чтобы очередь была зарегистрирована в self._queues.
        """
        await self._ensure_connection()

        try:
            body = json.dumps(message, ensure_ascii=False, default=str).encode("utf-8")

            msg = Message(
                body=body,
                delivery_mode=DeliveryMode.PERSISTENT,
                correlation_id=correlation_id,
                reply_to=reply_to,
                headers=headers or {},
                content_type="application/json",
                content_encoding="utf-8",
            )

            await self._channel.default_exchange.publish(msg, routing_key=routing_key)
            logger.debug("Сообщение отправлено напрямую в '%s'", routing_key)
            return True
        except Exception as e:
            logger.error("Ошибка publish_raw в '%s': %s", routing_key, e)
            return False


    # ==================== АВТО-ОПРОС ====================

    async def start_polling(
            self,
            queue_name: str,
            callback: Callable[[Dict[str, Any], AbstractIncomingMessage], Awaitable[None]],
    ) -> None:
        """
        Запуск автоматического опроса очереди каждую секунду.

        Args:
            queue_name: Название очереди
            callback: Асинхронная функция-обработчик
        """
        await self._ensure_connection()

        if queue_name not in self._queues:
            raise ValueError(f"Очередь '{queue_name}' не зарегистрирована")

        if queue_name in self._poll_tasks:
            logger.warning(f"Polling для '{queue_name}' уже запущен")
            return

        self._handlers[queue_name] = callback

        task = asyncio.create_task(
            self._poll_loop(queue_name),
            name=f"poll_{queue_name}",
        )
        self._poll_tasks[queue_name] = task

        logger.info(f"Polling для '{queue_name}' запущен (интервал={self.poll_interval}s)")

    async def _poll_loop(self, queue_name: str) -> None:
        """
        Бесконечный цикл опроса очереди каждую секунду.
        """
        callback = self._handlers[queue_name]
        queue = self._queues[queue_name]

        while not self._stopping:
            try:
                # Пытаемся получить одно сообщение
                message = await queue.get(fail=False)

                if message is None:
                    # Очередь пуста — ждём poll_interval
                    await asyncio.sleep(self.poll_interval)
                    continue

                # Обрабатываем сообщение
                await self._handle_message(message, callback, queue_name)

                # Если сообщений много — сразу берём следующее без задержки
                # (это ускорит обработку при высокой нагрузке)
                continue

            except asyncio.CancelledError:
                logger.info(f"Polling '{queue_name}' остановлен")
                raise
            except Exception as e:
                logger.error(f"Ошибка в polling '{queue_name}': {e}")
                await asyncio.sleep(self.poll_interval)

    async def _handle_message(
            self,
            message: AbstractIncomingMessage,
            callback: Callable,
            queue_name: str,
    ) -> None:
        """Обработка одного сообщения с ack/nack"""
        try:
            # Парсим JSON
            try:
                body = json.loads(message.body.decode("utf-8"))
            except json.JSONDecodeError as e:
                logger.error(f"Некорректный JSON в '{queue_name}': {e}")
                # Отклоняем без возврата в очередь
                await message.reject(requeue=False)
                return

            # Вызываем обработчик
            await callback(body, message)

            # Подтверждаем успешную обработку
            await message.ack()

        except Exception as e:
            logger.error(f"Ошибка обработки сообщения из '{queue_name}': {e}")
            # Возвращаем в очередь при ошибке
            try:
                await message.nack(requeue=True)
            except Exception as nack_err:
                logger.error(f"Ошибка nack: {nack_err}")

    async def stop_polling(self, queue_name: str) -> None:
        """Остановка polling для конкретной очереди"""
        if queue_name in self._poll_tasks:
            task = self._poll_tasks.pop(queue_name)
            self._handlers.pop(queue_name, None)
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            logger.info(f"Polling для '{queue_name}' остановлен")

    # ==================== СИНХРОННОЕ ЧТЕНИЕ ====================

    async def get_one(
            self,
            queue_name: str,
            auto_ack: bool = False,
            timeout: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        """Получить одно сообщение вручную"""
        await self._ensure_connection()

        if queue_name not in self._queues:
            raise ValueError(f"Очередь '{queue_name}' не зарегистрирована")

        queue = self._queues[queue_name]

        try:
            message = await asyncio.wait_for(
                queue.get(fail=False),
                timeout=timeout,
            )

            if message is None:
                return None

            body = json.loads(message.body.decode("utf-8"))

            if auto_ack:
                await message.ack()

            return {
                "body": body,
                "message": message,
                "correlation_id": message.correlation_id,
                "headers": message.headers,
            }
        except asyncio.TimeoutError:
            return None
        except Exception as e:
            logger.error(f"Ошибка получения из '{queue_name}': {e}")
            raise

    # ==================== УТИЛИТЫ ====================

    async def get_queue_size(self, queue_name: str) -> int:
        """Получить размер очереди"""
        await self._ensure_connection()

        if queue_name not in self._queues:
            raise ValueError(f"Очередь '{queue_name}' не зарегистрирована")

        result = await self._channel.declare_queue(
            queue_name,
            passive=True,
            durable=True,
        )
        return result.declaration_result.message_count

    async def purge_queue(self, queue_name: str) -> int:
        """Очистить очередь"""
        await self._ensure_connection()

        if queue_name not in self._queues:
            raise ValueError(f"Очередь '{queue_name}' не зарегистрирована")

        result = await self._queues[queue_name].purge()
        logger.warning(f"Очередь '{queue_name}' очищена, удалено: {result}")
        return result

    def is_polling(self, queue_name: str) -> bool:
        """Проверка, запущен ли polling для очереди"""
        return queue_name in self._poll_tasks and not self._poll_tasks[queue_name].done()

