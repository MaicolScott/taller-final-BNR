param(
    [string]$BaseUrl = "http://localhost:8080",
    [string]$DeviceId = "esp32_demo",
    [switch]$Alertas
)
Write-Host "Simulador IoT: enviando datos cada 10 segundos a $BaseUrl/sensor-data"
Write-Host "Presiona Ctrl+C para detenerlo."
while ($true) {
    if ($Alertas) {
        $temp = Get-Random -Minimum 36.0 -Maximum 42.0
        $agua = Get-Random -Minimum 0 -Maximum 2
    } else {
        $temp = Get-Random -Minimum 22.0 -Maximum 32.0
        $agua = Get-Random -Minimum 2 -Maximum 5
    }
    $dato = @{
        deviceId = $DeviceId
        temperatura = [math]::Round($temp, 2)
        humedad = [math]::Round((Get-Random -Minimum 45.0 -Maximum 85.0), 2)
        nivelAgua = $agua
    } | ConvertTo-Json -Compress
    try {
        $result = Invoke-RestMethod -Uri ($BaseUrl.TrimEnd('/') + "/sensor-data") -Method Post -ContentType "application/json" -Body $dato -TimeoutSec 5
        Write-Host "$(Get-Date -Format HH:mm:ss) OK $dato" -ForegroundColor Green
    } catch {
        Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    }
    Start-Sleep -Seconds 10
}
