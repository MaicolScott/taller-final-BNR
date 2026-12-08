param([string]$BaseUrl = "http://localhost:8080", [string]$DeviceId = "esp32_demo")
$base = $BaseUrl.TrimEnd('/')
$dato = @{ deviceId=$DeviceId; temperatura=25.50; humedad=63.20; nivelAgua=3 } | ConvertTo-Json
Invoke-RestMethod "$base/api/health"
Invoke-RestMethod "$base/sensor-data" -Method Post -ContentType "application/json" -Body $dato
Invoke-RestMethod "$base/api/dashboard?deviceId=$DeviceId" | ConvertTo-Json -Depth 8
