$ErrorActionPreference = "Stop"

Write-Host "1) Загружаем файл через uploader"
$resp = curl.exe -s -X POST "http://localhost:8001/upload?seed=42"
$cid  = ($resp | ConvertFrom-Json).cid
Write-Host "   CID=$cid"

Write-Host "2) Скачиваем с ноды 1"
curl.exe -s "http://localhost:8000/files/$cid" -o "$env:TEMP\orig.bin"

Write-Host "3) Останавливаем ноду 1"
docker compose stop ipfs-node-1

Write-Host "4) Скачиваем тот же CID с ноды 2"
curl.exe -s "http://localhost:8002/files/$cid" -o "$env:TEMP\copy.bin"

Write-Host "5) Сравниваем"
$h1 = (Get-FileHash "$env:TEMP\orig.bin" -Algorithm SHA256).Hash
$h2 = (Get-FileHash "$env:TEMP\copy.bin" -Algorithm SHA256).Hash
if ($h1 -eq $h2) {
    Write-Host "OK: репликация работает" -ForegroundColor Green
} else {
    Write-Host "ОШИБКА: файлы различаются" -ForegroundColor Red
    exit 1
}

Write-Host "Поднимаем ноду 1 обратно..."
docker compose start ipfs-node-1
