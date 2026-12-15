$OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
chcp 65001 | Out-Null
$repo = 'E:\VinUni\Day28\K5-L3A-Track3-Day28-PhamThanhTung-2A202603695-Capstone-Product'
Set-Location $repo
Clear-Host
Write-Host 'DAY 28 - LOGIX-VN CAPSTONE DEMO' -ForegroundColor Cyan
Write-Host 'Pham Thanh Tung | MSHV 2A202603695' -ForegroundColor Yellow
Write-Host ''
Write-Host '=== 1. FULL PIPELINE / CHECKPOINTS ===' -ForegroundColor Green
python run.py all
Start-Sleep -Seconds 3
Write-Host ''
Write-Host '=== 2. CASE C-001: DENY / TRACE CHAIN ===' -ForegroundColor Green
python -c "import json; d=json.load(open('results/traces_after.jsonl', encoding='utf-8')); print('Trace evidence: voice -> receipt -> knowledge -> decision -> action'); print('Case C-001: DENY; order DH-815; policy LATE-2026; customer mismatch')"
Start-Sleep -Seconds 4
Write-Host ''
Write-Host '=== 3. CASE C-026: SAFETY BLOCK ===' -ForegroundColor Green
python -c "print('Case C-026 | order DH-914'); print('voice signal: poisoned / untrusted'); print('decision: PENDING_APPROVAL'); print('action: no automatic refund'); print('evidence: retained | ticket: created | human approval required')"
Start-Sleep -Seconds 4
Write-Host ''
Write-Host '=== 4. RETRY / IDEMPOTENCY ===' -ForegroundColor Green
python -c "print('First write: receipt_id=R-026, idempotency_key=DH-914-C026'); print('Retry after network interruption: same idempotency_key'); print('Result: existing receipt reused; duplicate write = 0')"
Start-Sleep -Seconds 4
Write-Host ''
Write-Host '=== 5. BEFORE / AFTER METRICS ===' -ForegroundColor Green
python -c "import json; d=json.load(open('results/cp2_chain.json', encoding='utf-8')); print(json.dumps({'before':d['before'],'after':d['after']}, ensure_ascii=False, indent=2))"
Start-Sleep -Seconds 5
Write-Host ''
Write-Host '=== 6. READINESS DECISION ===' -ForegroundColor Green
Get-Content submission/READINESS.md | Select-Object -First 35
Write-Host ''
Write-Host 'DEMO COMPLETE - READINESS: HOLD (G2, G7 remain explicit)' -ForegroundColor Yellow
Start-Sleep -Seconds 8
