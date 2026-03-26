# Лабораторна робота №4 — AWS Serverless
## Варіант #17: Алерти порогу (Threshold Alerts)

**Студент:** Савченко Андрій  
**Варіант:** #17  
**Стек:** API Gateway HTTP API v2 → Lambda (Python 3.12) → DynamoDB + SNS  

---

## Архітектура

```
Client (curl)
    │
    │ POST /metrics {"metric_name":"cpu_usage","value":95}
    ▼
Amazon API Gateway (HTTP API v2)
    │ your-prefix-api
    │
    │ ANY /{proxy+}
    ▼
AWS Lambda (Python 3.12)
    │ your-prefix-lambda
    │
    ├─── GET Item ──────► DynamoDB (your-prefix-table)
    │                      { metric_name: "cpu_usage", threshold: 80 }
    │
    └─── Publish ────────► SNS Topic (your-prefix-alerts)
                            └──► Email підписник
```

---

## Структура репозиторію

```
lab4/
├── modules/
│   ├── dynamodb/       # Модуль таблиці з порогами
│   ├── lambda/         # Модуль функції + IAM ролі
│   ├── sns/            # Модуль топіку алертів
│   └── api_gateway/    # Модуль HTTP API v2
├── envs/dev/           # Середовище розгортання dev
│   ├── main.tf         # Root module: виклики модулів + outputs
│   └── backend.tf      # S3 backend + версії провайдерів
├── src/
│   └── app.py          # Бізнес-логіка Lambda (Python 3.12)
├── .gitignore
└── README.md
```

---

## Кроки розгортання

### 1. Попередні вимоги

```powershell
# Windows — перевірка інструментів
aws --version          # має бути >= 2.x
terraform version      # має бути >= 1.10.0
```

### 2. Налаштування AWS credentials

```powershell
aws configure
# AWS Access Key ID: AKIA...
# AWS Secret Access Key: ...
# Default region name: eu-central-1
# Default output format: json
```

### 3. Створення S3 backend bucket (один раз!)

```powershell
# PowerShell
$BUCKET = "tf-state-lab4-your-prefix"
aws s3api create-bucket --bucket $BUCKET --region eu-central-1 `
  --create-bucket-configuration LocationConstraint=eu-central-1
aws s3api put-bucket-versioning --bucket $BUCKET `
  --versioning-configuration Status=Enabled
```

```bash
# WSL/bash
BUCKET="tf-state-lab4-your-prefix"
aws s3api create-bucket --bucket $BUCKET --region eu-central-1 \
  --create-bucket-configuration LocationConstraint=eu-central-1
aws s3api put-bucket-versioning --bucket $BUCKET \
  --versioning-configuration Status=Enabled
```

### 4. Змінити email у envs/dev/main.tf

```hcl
locals {
  prefix      = "your-prefix"
  alert_email = "ВАШ_РЕАЛЬНИЙ_EMAIL@example.com"  # ← змінити!
}
```

### 5. Terraform init → plan → apply

```powershell
# PowerShell — перейти у директорію середовища
cd D:\lpnu\8sem\hmar\lab4\envs\dev

terraform init
terraform fmt -recursive
terraform validate
terraform plan
terraform apply -auto-approve
```

### 6. Підтвердити email підписку SNS

Після `terraform apply` на вашу пошту прийде лист від AWS SNS.
**ОБОВ'ЯЗКОВО натисніть "Confirm subscription"** — без цього алерти не надсилатимуться.

### 7. Заповнити DynamoDB тестовими порогами (seed data)

```powershell
# PowerShell
$TABLE = "your-prefix-table"

aws dynamodb put-item --table-name $TABLE --region eu-central-1 `
  --item '{"metric_name":{"S":"cpu_usage"},"threshold":{"N":"80"}}'

aws dynamodb put-item --table-name $TABLE --region eu-central-1 `
  --item '{"metric_name":{"S":"memory_usage"},"threshold":{"N":"90"}}'

aws dynamodb put-item --table-name $TABLE --region eu-central-1 `
  --item '{"metric_name":{"S":"disk_usage"},"threshold":{"N":"95"}}'

aws dynamodb put-item --table-name $TABLE --region eu-central-1 `
  --item '{"metric_name":{"S":"error_rate"},"threshold":{"N":"5"}}'
```

```bash
# WSL/bash
TABLE="your-prefix-table"

aws dynamodb put-item --table-name $TABLE --region eu-central-1 \
  --item '{"metric_name":{"S":"cpu_usage"},"threshold":{"N":"80"}}'

aws dynamodb put-item --table-name $TABLE --region eu-central-1 \
  --item '{"metric_name":{"S":"memory_usage"},"threshold":{"N":"90"}}'
```

### 8. Тестування API

```powershell
# Отримати URL
$API_URL = terraform output -raw api_url
Write-Host "API URL: $API_URL"

# --- Тест 1: АЛЕРТ (value > threshold) ---
Invoke-RestMethod -Uri "$API_URL/metrics" -Method POST `
  -ContentType "application/json" `
  -Body '{"metric_name":"cpu_usage","value":95}'
# Очікувано: {"alert_sent":true,"metric_name":"cpu_usage","value":95.0,"threshold":80.0}

# --- Тест 2: НЕ АЛЕРТ (value <= threshold) ---
Invoke-RestMethod -Uri "$API_URL/metrics" -Method POST `
  -ContentType "application/json" `
  -Body '{"metric_name":"cpu_usage","value":50}'
# Очікувано: {"alert_sent":false,...}

# --- Тест 3: Метрика не знайдена (404) ---
Invoke-RestMethod -Uri "$API_URL/metrics" -Method POST `
  -ContentType "application/json" `
  -Body '{"metric_name":"unknown_metric","value":100}'
# Очікувано: HTTP 404
```

```bash
# WSL/bash
API_URL=$(terraform output -raw api_url)

# Тест 1: алерт
curl -X POST "$API_URL/metrics" \
  -H "Content-Type: application/json" \
  -d '{"metric_name":"cpu_usage","value":95}' | python3 -m json.tool

# Тест 2: без алерту
curl -X POST "$API_URL/metrics" \
  -H "Content-Type: application/json" \
  -d '{"metric_name":"cpu_usage","value":50}' | python3 -m json.tool
```

### 9. Перевірка логів у CloudWatch

```powershell
# PowerShell
$LOG_GROUP = "/aws/lambda/your-prefix-lambda"

# Список log streams (остання сесія)
aws logs describe-log-streams --log-group-name $LOG_GROUP `
  --order-by LastEventTime --descending --max-items 1 --region eu-central-1

# Читання логів останнього stream
$STREAM = (aws logs describe-log-streams --log-group-name $LOG_GROUP `
  --order-by LastEventTime --descending --max-items 1 `
  --region eu-central-1 --query 'logStreams[0].logStreamName' --output text)

aws logs get-log-events --log-group-name $LOG_GROUP `
  --log-stream-name $STREAM --region eu-central-1
```

### 10. Знищення інфраструктури (ОБОВ'ЯЗКОВО після захисту!)

```powershell
terraform destroy -auto-approve
# Перевірка що ресурси видалені:
aws lambda list-functions --region eu-central-1 | Select-String "savchenko"
aws dynamodb list-tables --region eu-central-1
```

---
