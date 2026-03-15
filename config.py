import os
from dotenv import load_dotenv

load_dotenv()

# ── AWS Credentials ───────────────────────────────────────────────────────────
# These are read from your .env file.
# You do NOT need the AWS CLI installed — just fill in .env
AWS_REGION            = os.getenv("AWS_REGION", "us-east-1")
AWS_ACCESS_KEY_ID     = os.getenv("AWS_ACCESS_KEY_ID", "")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "")

# ── Bedrock Knowledge Base ────────────────────────────────────────────────────
KNOWLEDGE_BASE_ID = os.getenv("KNOWLEDGE_BASE_ID", "")
BEDROCK_MODEL_ARN = os.getenv(
    "BEDROCK_MODEL_ARN",
    "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0"
)

# ── Lambda ────────────────────────────────────────────────────────────────────
LAMBDA_FUNCTION_NAME = os.getenv("LAMBDA_FUNCTION_NAME", "gov-chatbot-handler")

# ── S3 ────────────────────────────────────────────────────────────────────────
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "")

# ── Mode ──────────────────────────────────────────────────────────────────────
# "demo"   → no AWS needed, returns mock answers  (default until you set up AWS)
# "direct" → calls Bedrock Knowledge Base directly
# "lambda" → routes through your Lambda function
INVOKE_MODE = os.getenv("INVOKE_MODE", "demo")
