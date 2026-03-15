# GovAssist — AI Government Services Chatbot

Powered by AWS Bedrock (Claude AI) · Lambda · S3 · Flask

---

## How to Run — Step by Step

### STEP 1 — Install Python dependencies

Open PowerShell in the project folder and run:

```
pip install -r requirements.txt
```

---

### STEP 2 — Start in Demo Mode (no AWS needed)

Copy the env file:
```
copy .env.example .env
```

The default mode is `demo` — the chatbot works immediately with built-in answers.

Run the app:
```
python app.py
```

Open your browser at **http://localhost:5000**

The chatbot will answer questions about passports, licenses, taxes, benefits, etc.

---

### STEP 3 — Connect to AWS (for live Bedrock AI answers)

#### Option A — Interactive Wizard (easiest, no AWS CLI needed)
```
python setup_aws.py
```
This will ask for your AWS keys, test them, and write your `.env` automatically.

#### Option B — Manual .env setup
Edit `.env` and fill in:
```
AWS_ACCESS_KEY_ID=your-access-key-here
AWS_SECRET_ACCESS_KEY=your-secret-key-here
AWS_REGION=us-east-1
INVOKE_MODE=direct
```

**Where to get AWS keys:**
1. Go to https://console.aws.amazon.com
2. Click your name (top right) → Security credentials
3. Scroll to "Access keys" → Create access key
4. Choose "Local code" → copy both keys

---

### STEP 4 — Enable Bedrock Model Access

1. Go to https://console.aws.amazon.com/bedrock
2. Click "Model access" in the left menu
3. Click "Manage model access"
4. Check "Claude 3 Sonnet" → Save changes

This is free to enable — you only pay per API call.

---

### STEP 5 — Create Knowledge Base (connects S3 docs to Bedrock)

Make sure your `.env` has valid AWS credentials, then run:
```
python scripts/setup_bedrock_kb.py
```

This will:
- Create an S3 bucket
- Upload sample government documents
- Create a Bedrock Knowledge Base
- Run the ingestion job

Copy the printed `KNOWLEDGE_BASE_ID` into your `.env`, then set:
```
INVOKE_MODE=direct
```

---

### STEP 6 — (Optional) Deploy Lambda

If you want serverless routing through Lambda:
```
python scripts/deploy_lambda.py
```
Then set `INVOKE_MODE=lambda` in `.env`.

---

### STEP 7 — Run with live AWS

```
python app.py
```

Open **http://localhost:5000** — now powered by real Bedrock AI.

---

## Quick Reference

| Command | What it does |
|---------|-------------|
| `python app.py` | Run the chatbot |
| `python setup_aws.py` | Configure AWS credentials interactively |
| `python scripts/setup_bedrock_kb.py` | Create S3 + Bedrock Knowledge Base |
| `python scripts/deploy_lambda.py` | Deploy Lambda function |

## Modes

| INVOKE_MODE | Description |
|-------------|-------------|
| `demo` | No AWS needed. Built-in mock answers. |
| `direct` | Calls Bedrock Knowledge Base directly. |
| `lambda` | Routes through Lambda → Bedrock. |

---

## Troubleshooting

**`ProfileNotFound` error** — Don't use `AWS_PROFILE`. Use `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` in `.env` instead.

**`Bedrock access denied`** — Enable Claude model access in AWS Console → Bedrock → Model access.

**`ResourceNotFoundException` on Knowledge Base** — Run `setup_bedrock_kb.py` first and copy the ID to `.env`.

**Voice input not working** — Use Chrome or Edge. Allow microphone permission when prompted.
