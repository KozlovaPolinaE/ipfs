# Mini-IPFS

Простое IPFS-подобное хранилище: файл режется на чанки, считается sha256,
манифест и блоки хранятся в SQLite, ноды реплицируют данные по HTTP.

## Запуск

    docker compose up --build -d

После запуска доступны:

- http://localhost:8000/docs  — Swagger ноды 1
- http://localhost:8002/docs  — Swagger ноды 2
- http://localhost:8001/docs  — Swagger uploader

## Загрузить файл

    curl.exe -X POST "http://localhost:8001/upload?seed=1"

## Скачать по CID

    curl.exe http://localhost:8000/files/ВАШ_CID -o out1.png
    curl.exe http://localhost:8002/files/ВАШ_CID -o out2.png

## Юнит-тесты

    docker compose run --rm ipfs-node-1 pytest test_core.py -v

## Сценарий репликации

    powershell -ExecutionPolicy Bypass -File scripts\replication.ps1

## Переменные окружения

- IPFS_PEER — адрес напарника для репликации
- DATABASE_URL — путь к базе данных SQLite
- CHUNK_SIZE — размер чанка в байтах (по умолчанию 262144)
