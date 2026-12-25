# Run from the repository root against a local, disposable demo database.
# Requires docker compose up -d --build and a staff user named by the operator.
$ErrorActionPreference = "Stop"
$base = "http://127.0.0.1:8000"
$username = Read-Host "Staff username"
$secure = Read-Host "Staff password" -AsSecureString
$credential = [System.Management.Automation.PSCredential]::new($username, $secure)
$loginBody = @{
    username = $username
    password = $credential.GetNetworkCredential().Password
} | ConvertTo-Json
$login = Invoke-RestMethod -Method Post -Uri "$base/api/auth/login" -ContentType "application/json" -Body $loginBody -SessionVariable session
Remove-Variable loginBody,credential,secure
$headers = @{"X-CSRF-Token" = $login.csrf_token}
function Send-Api($method, $path, $data) {
    Invoke-RestMethod -Method $method -Uri "$base$path" -WebSession $session -Headers $headers -ContentType "application/json" -Body ($data | ConvertTo-Json -Depth 8)
}
$before = Invoke-RestMethod -Uri "$base/api/admin/statistics" -WebSession $session
$categories = Invoke-RestMethod -Uri "$base/api/categories"
if ($categories.Count -eq 0) { throw "Seed categories first: docker compose exec backend python -m app.seed" }
$workerStopped = $false
try {
    docker compose stop statistics-worker
    if ($LASTEXITCODE -ne 0) { throw "Could not stop worker" }
    $workerStopped = $true
    $product = Send-Api "Post" "/api/products" @{
        name = "Compose smoke test $([guid]::NewGuid().ToString('N').Substring(0,8))"
        price_grosz = 12999
        stock = 1
        category_id = [int](@($categories)[0].id)
    }
    $receipt = Send-Api "Post" "/api/orders" @{
        contact = @{ name = "Jan Testowy"; email = "jan@example.com" }
        address = "Test address"
        items = @(@{ product_id = $product.id; quantity = 1 })
        request_id = [guid]::NewGuid().ToString()
        expected_total_grosz = 12999
    }
    foreach ($state in @("processing","shipped","completed")) {
        $null = Send-Api "Patch" "/api/admin/orders/$($receipt.order_id)" @{ status = $state }
    }
    Start-Sleep -Seconds 5
    docker compose exec -T rabbitmq rabbitmqctl list_queues name messages_ready messages_unacknowledged
    if ($LASTEXITCODE -ne 0) { throw "Could not inspect queue" }
    $whileStopped = Invoke-RestMethod -Uri "$base/api/admin/statistics" -WebSession $session
    if ($whileStopped.completed_count -ne $before.completed_count) {
        throw "Unexpected statistics change while worker was stopped. Use an isolated demo."
    }
    docker compose start statistics-worker
    if ($LASTEXITCODE -ne 0) { throw "Could not start worker" }
    $workerStopped = $false
    $deadline = (Get-Date).AddSeconds(30)
    do {
        Start-Sleep -Seconds 2
        $after = Invoke-RestMethod -Uri "$base/api/admin/statistics" -WebSession $session
        if ($after.completed_count -eq ($before.completed_count + 1) -and
            $after.revenue_grosz -eq ($before.revenue_grosz + 12999)) {
            Write-Host "PASS: statistics increased by one completed sale and 12999 grosz."
            break
        }
    } while ((Get-Date) -lt $deadline)
    if ($after.completed_count -ne ($before.completed_count + 1) -or
        $after.revenue_grosz -ne ($before.revenue_grosz + 12999)) {
        throw "Statistics did not converge; inspect publisher and worker logs."
    }
} finally {
    if ($workerStopped) { docker compose start statistics-worker }
    try { $null = Invoke-RestMethod -Method Post -Uri "$base/api/auth/logout" -WebSession $session -Headers $headers } catch {}
}
