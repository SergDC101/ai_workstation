import asyncio
from datetime import datetime
from sqlalchemy import text

from src.database import get_async_session


async def add_provider_data():
    """Вставка провайдеров в таблицу"""
    async for session in get_async_session():
        try:
            await session.execute(
                text("""
                            INSERT INTO public.provider (uuid, name) VALUES
                                (gen_random_uuid(), 'Ollama'),
                                (gen_random_uuid(), 'Yandex')
                            ON CONFLICT (name) DO NOTHING
                            """)
            )
            await session.commit()
            print("Провайдеры успешно вставлены!")
        except Exception as e:
            await session.rollback()
            print(f"Ошибка при вставке провайдеров: {e}")
            raise
        finally:
            await session.close()


async def add_model_data():
    """Вставка моделей в таблицу"""
    async for session in get_async_session():
        try:
            await session.execute(
                text("""
                            INSERT INTO public.model (uuid, name) VALUES
                                (gen_random_uuid(), 'gemma3'),
                                (gen_random_uuid(), 'bge-m3'),
                                (gen_random_uuid(), 'qwen2.5:14'),
                                (gen_random_uuid(), 'qllama/multilingual-e5-large-instruct:f16'),
                                (gen_random_uuid(), 'aliceai-llm')
                            ON CONFLICT (name) DO NOTHING
                            """)
            )
            await session.commit()
            print("Модели успешно вставлены!")
        except Exception as e:
            await session.rollback()
            print(f"Ошибка при вставке моделей: {e}")
            raise
        finally:
            await session.close()


async def add_provider_model_data():
    """Вставка связей провайдеров с моделями в таблицу provider_model"""
    async for session in get_async_session():
        try:
            # Ollama модели
            await session.execute(
                text("""
                            INSERT INTO public.provider_model (provider_id, model_id, model_type)
                            SELECT
                                (SELECT uuid FROM provider WHERE name = 'Ollama'),
                                (SELECT uuid FROM model WHERE name = 'gemma3'),
                                'chat'
                            WHERE NOT EXISTS (
                                SELECT 1 FROM provider_model
                                WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Ollama')
                                AND model_id = (SELECT uuid FROM model WHERE name = 'gemma3')
                                AND model_type = 'chat'
                            )
                            """)
            )
            await session.execute(
                text("""
                            INSERT INTO public.provider_model (provider_id, model_id, model_type)
                            SELECT
                                (SELECT uuid FROM provider WHERE name = 'Ollama'),
                                (SELECT uuid FROM model WHERE name = 'bge-m3'),
                                'embedding'
                            WHERE NOT EXISTS (
                                SELECT 1 FROM provider_model
                                WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Ollama')
                                AND model_id = (SELECT uuid FROM model WHERE name = 'bge-m3')
                                AND model_type = 'embedding'
                            )
                            """)
            )
            await session.execute(
                text("""
                            INSERT INTO public.provider_model (provider_id, model_id, model_type)
                            SELECT
                                (SELECT uuid FROM provider WHERE name = 'Ollama'),
                                (SELECT uuid FROM model WHERE name = 'qwen2.5:14'),
                                'chat'
                            WHERE NOT EXISTS (
                                SELECT 1 FROM provider_model
                                WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Ollama')
                                AND model_id = (SELECT uuid FROM model WHERE name = 'qwen2.5:14')
                                AND model_type = 'chat'
                            )
                            """)
            )
            await session.execute(
                text("""
                            INSERT INTO public.provider_model (provider_id, model_id, model_type)
                            SELECT
                                (SELECT uuid FROM provider WHERE name = 'Ollama'),
                                (SELECT uuid FROM model WHERE name = 'qllama/multilingual-e5-large-instruct:f16'),
                                'embedding'
                            WHERE NOT EXISTS (
                                SELECT 1 FROM provider_model
                                WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Ollama')
                                AND model_id = (SELECT uuid FROM model WHERE name = 'qllama/multilingual-e5-large-instruct:f16')
                                AND model_type = 'embedding'
                            )
                            """)
            )
            # Yandex модели
            await session.execute(
                text("""
                            INSERT INTO public.provider_model (provider_id, model_id, model_type)
                            SELECT
                                (SELECT uuid FROM provider WHERE name = 'Yandex'),
                                (SELECT uuid FROM model WHERE name = 'aliceai-llm'),
                                'chat'
                            WHERE NOT EXISTS (
                                SELECT 1 FROM provider_model
                                WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Yandex')
                                AND model_id = (SELECT uuid FROM model WHERE name = 'aliceai-llm')
                                AND model_type = 'chat'
                            )
                            """)
            )
            await session.execute(
                text("""
                            INSERT INTO public.provider_model (provider_id, model_id, model_type)
                            SELECT
                                (SELECT uuid FROM provider WHERE name = 'Yandex'),
                                (SELECT uuid FROM model WHERE name = 'text-embeddings-v2-doc'),
                                'chat'
                            WHERE NOT EXISTS (
                                SELECT 1 FROM provider_model
                                WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Yandex')
                                AND model_id = (SELECT uuid FROM model WHERE name = 'text-embeddings-v2-doc')
                                AND model_type = 'embedding'
                            )
                            """)
            )
            await session.commit()
            print("Связи провайдеров с моделями успешно вставлены!")
        except Exception as e:
            await session.rollback()
            print(f"Ошибка при вставке связей провайдеров с моделями: {e}")
            raise
        finally:
            await session.close()

async def add_chatwoot_client_data():
    """Вставка клиента Chatwoot, если его ещё нет"""
    async for session in get_async_session():
        try:
            await session.execute(
                text("""
                            INSERT INTO public.client (uuid, name, auth_token,private, date_create, date_update)
                            SELECT
                                gen_random_uuid(),
                                'Chatwoot',
                                gen_random_uuid(),
                                True,
                                NOW(),
                                NOW()
                            WHERE NOT EXISTS (
                                SELECT 1 FROM client
                                WHERE name = 'Chatwoot'
                            )
                            """)
            )
            await session.commit()
        except Exception as e:
            await session.rollback()
            raise e

async def main():
    await add_provider_data()
    await add_model_data()
    await add_provider_model_data()
    await add_chatwoot_client_data()

if __name__ == '__main__':
    asyncio.run(main())