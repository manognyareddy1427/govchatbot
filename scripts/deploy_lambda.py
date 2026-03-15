"""
Packages and deploys (or updates) the Lambda function.

Usage:
  python scripts/deploy_lambda.py

Env vars:
  AWS_REGION, AWS_PROFILE, LAMBDA_FUNCTION_NAME, LAMBDA_ROLE_ARN,
  KNOWLEDGE_BASE_ID, BEDROCK_MODEL_ARN
"""
import os
import io
import zipfile
import boto3
from botocore.exceptions import ClientError

REGION = os.getenv("AWS_REGION", "us-east-1")
PROFILE = os.getenv("AWS_PROFILE", "default")
FUNCTION_NAME = os.getenv("LAMBDA_FUNCTION_NAME", "gov-chatbot-handler")
ROLE_ARN = os.getenv("LAMBDA_ROLE_ARN", "arn:aws:iam::YOUR_ACCOUNT_ID:role/LambdaBedrockRole")
KB_ID = os.getenv("KNOWLEDGE_BASE_ID", "your-kb-id")
MODEL_ARN = os.getenv(
    "BEDROCK_MODEL_ARN",
    "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0",
)

session = boto3.Session(profile_name=PROFILE)
lambda_client = session.client("lambda", region_name=REGION)


def zip_lambda() -> bytes:
    """Zip lambda/handler.py into an in-memory buffer."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write("lambda/handler.py", "handler.py")
    buf.seek(0)
    return buf.read()


def deploy():
    zip_bytes = zip_lambda()
    env_vars = {
        "Variables": {
            "KNOWLEDGE_BASE_ID": KB_ID,
            "BEDROCK_MODEL_ARN": MODEL_ARN,
            "AWS_REGION": REGION,
        }
    }

    try:
        # Try update first
        lambda_client.update_function_code(
            FunctionName=FUNCTION_NAME,
            ZipFile=zip_bytes,
        )
        lambda_client.update_function_configuration(
            FunctionName=FUNCTION_NAME,
            Environment=env_vars,
        )
        print(f"✅ Lambda updated: {FUNCTION_NAME}")

    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceNotFoundException":
            # Create new function
            lambda_client.create_function(
                FunctionName=FUNCTION_NAME,
                Runtime="python3.12",
                Role=ROLE_ARN,
                Handler="handler.lambda_handler",
                Code={"ZipFile": zip_bytes},
                Timeout=30,
                MemorySize=256,
                Environment=env_vars,
                Description="Gov Chatbot — Bedrock Knowledge Base handler",
            )
            print(f"✅ Lambda created: {FUNCTION_NAME}")
        else:
            raise


if __name__ == "__main__":
    print("\n=== Deploying Lambda Function ===\n")
    deploy()
    print(f"\n📋 Add this to your .env file:\n   LAMBDA_FUNCTION_NAME={FUNCTION_NAME}\n")
