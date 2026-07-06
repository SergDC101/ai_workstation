-- =============================
-- Создание провайдеров
-- =============================
INSERT INTO provider (uuid, name) VALUES
    (gen_random_uuid(), 'Ollama'),
    (gen_random_uuid(), 'Yandex');

-- =============================
-- Создание моделей
-- =============================
INSERT INTO model (uuid, name) VALUES
    (gen_random_uuid(), 'gemma3'),
    (gen_random_uuid(), 'bge-m3'),
    (gen_random_uuid(), 'qwen2.5:14'),
    (gen_random_uuid(), 'qllama/multilingual-e5-large-instruct:f16'),
    (gen_random_uuid(), 'aliceai-llm');

-- =============================
-- Связывание провайдеров с моделями (provider_model)
-- =============================

-- Ollama модели
INSERT INTO provider_model (provider_id, model_id, model_type)
SELECT
    (SELECT uuid FROM provider WHERE name = 'Ollama'),
    (SELECT uuid FROM model WHERE name = 'gemma3'),
    'chat'
WHERE NOT EXISTS (
    SELECT 1 FROM provider_model
    WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Ollama')
    AND model_id = (SELECT uuid FROM model WHERE name = 'gemma3')
    AND model_type = 'chat'
);

INSERT INTO provider_model (provider_id, model_id, model_type)
SELECT
    (SELECT uuid FROM provider WHERE name = 'Ollama'),
    (SELECT uuid FROM model WHERE name = 'bge-m3'),
    'embedding'
WHERE NOT EXISTS (
    SELECT 1 FROM provider_model
    WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Ollama')
    AND model_id = (SELECT uuid FROM model WHERE name = 'bge-m3')
    AND model_type = 'embedding'
);

INSERT INTO provider_model (provider_id, model_id, model_type)
SELECT
    (SELECT uuid FROM provider WHERE name = 'Ollama'),
    (SELECT uuid FROM model WHERE name = 'qwen2.5:14'),
    'chat'
WHERE NOT EXISTS (
    SELECT 1 FROM provider_model
    WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Ollama')
    AND model_id = (SELECT uuid FROM model WHERE name = 'qwen2.5:14')
    AND model_type = 'chat'
);

INSERT INTO provider_model (provider_id, model_id, model_type)
SELECT
    (SELECT uuid FROM provider WHERE name = 'Ollama'),
    (SELECT uuid FROM model WHERE name = 'qllama/multilingual-e5-large-instruct:f16'),
    'embedding'
WHERE NOT EXISTS (
    SELECT 1 FROM provider_model
    WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Ollama')
    AND model_id = (SELECT uuid FROM model WHERE name = 'qllama/multilingual-e5-large-instruct:f16')
    AND model_type = 'embedding'
);

-- Yandex модели
INSERT INTO provider_model (provider_id, model_id, model_type)
SELECT
    (SELECT uuid FROM provider WHERE name = 'Yandex'),
    (SELECT uuid FROM model WHERE name = 'aliceai-llm'),
    'chat'
WHERE NOT EXISTS (
    SELECT 1 FROM provider_model
    WHERE provider_id = (SELECT uuid FROM provider WHERE name = 'Yandex')
    AND model_id = (SELECT uuid FROM model WHERE name = 'aliceai-llm')
    AND model_type = 'chat'
);