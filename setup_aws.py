"""
GovAssist — AWS Setup Wizard
Run this once to configure your .env file with AWS credentials.
No AWS CLI required.

Usage:
    python setup_aws.py
"""
import os
import sys
import json
import boto3
from pathlib import Path

ENV_FILE = Path(".env")

def ask(prompt, default="", secret=False):
    if default:
        prompt = f"{prompt} [{default}]: "
    else:
        prompt = f"{prompt}: "
    if secret:
        import getpass
        val = getpass.getpass(prompt)
    else:
        val = input(prompt).strip()
    return val or default

def write_env(values: dict):
    lines = []
    if ENV_FILE.exists():
        existing = {}
        for line in ENV_FILE.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                existing[k.strip()] = v.strip()
        existing.update(values)
        values = existing
    for k, v in values.items():
        lines.append(f"{k}={v}")
    ENV_FILE.write_text("\n".join(lines) + "\n")
    print(f"\n✅ Saved to .env\n")

def test_credentials(key_id, secret, region):
    try:
        session = boto3.Session(
            aws_access_key_id=key_id,
            aws_secret_access_key=secret,
            region_name=region,
        )
        sts = session.client("sts")
        identity = sts.get_caller_identity()
        print(f"✅ Credentials valid! Account: {identity['Account']}, User: {identity['Arn'].split('/')[-1]}")
        return identity["Account"]
    except Exception as e:
        print(f"❌ Credential test failed: {e}")
        return None

def check_bedrock_access(session, region):
    try:
        client = session.client("bedrock", region_name=region)
        models = client.list_foundation_models(byOutputModality="TEXT")
        claude = [m for m in models["modelSummaries"] if "claude" in m["modelId"].lower()]
        if claude:
            print(f"✅ Bedrock access confirmed. Claude models available: {len(claude)}")
            return True
        else:
            print("⚠️  Bedrock accessible but no Claude models found. Enable model access in AWS Console.")
            return False
    except Exception as e:
        print(f"❌ Bedrock access failed: {e}")
        print("   → Go to AWS Console → Bedrock → Model access → Enable Claude models")
        return False

def main():
    print("\n" + "="*55)
    print("  GovAssist — AWS Setup Wizard")
    print("="*55)
    print("\nThis wizard will configure your .env file.")
    print("Get your AWS keys from:")
    print("  AWS Console → IAM → Users → [your user]")
    print("  → Security credentials → Create access key\n")

    # Step 1: Credentials
    print("── Step 1: AWS Credentials ──────────────────────────")
    region   = ask("AWS Region", "us-east-1")
    key_id   = ask("AWS Access Key ID", secret=False)
    secret   = ask("AWS Secret Access Key", secret=True)

    if not key_id or not secret:
        print("❌ Access key and secret are required.")
        sys.exit(1)

    account_id = test_credentials(key_id, secret, region)
    if not account_id:
        print("\n⚠️  Saving credentials anyway — check your keys and try again.")
        account_id = "YOUR_ACCOUNT_ID"

    # Step 2: Bedrock check
    print("\n── Step 2: Checking Bedrock Access ──────────────────")
    session = boto3.Session(aws_access_key_id=key_id, aws_secret_access_key=secret, region_name=region)
    check_bedrock_access(session, region)

    # Step 3: S3 bucket name
    print("\n── Step 3: S3 Bucket ────────────────────────────────")
    bucket = ask("S3 bucket name for documents", f"gov-chatbot-docs-{account_id[:6]}")

    # Step 4: Mode
    print("\n── Step 4: Invoke Mode ──────────────────────────────")
    print("  demo   = no AWS calls, mock answers (test UI now)")
    print("  direct = call Bedrock Knowledge Base directly")
    print("  lambda = route through Lambda function")
    mode = ask("Mode", "direct")

    kb_id = ""
    if mode in ("direct", "lambda"):
        print("\n── Step 5: Knowledge Base ID ────────────────────────")
        print("  Run scripts/setup_bedrock_kb.py first to create one.")
        kb_id = ask("Knowledge Base ID (leave blank to set later)", "")

    # Write .env
    env_values = {
        "AWS_REGION":            region,
        "AWS_ACCESS_KEY_ID":     key_id,
        "AWS_SECRET_ACCESS_KEY": secret,
        "S3_BUCKET_NAME":        bucket,
        "INVOKE_MODE":           mode,
        "KNOWLEDGE_BASE_ID":     kb_id,
        "BEDROCK_MODEL_ARN":     f"arn:aws:bedrock:{region}::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0",
        "LAMBDA_FUNCTION_NAME":  "gov-chatbot-handler",
    }
    write_env(env_values)

    print("── Next Steps ───────────────────────────────────────")
    if mode == "demo":
        print("  python app.py   → open http://localhost:5000")
    elif mode == "direct":
        if not kb_id:
            print("  1. python scripts/setup_bedrock_kb.py")
            print("     (copy the KNOWLEDGE_BASE_ID into .env)")
        print("  2. python app.py   → open http://localhost:5000")
    elif mode == "lambda":
        if not kb_id:
            print("  1. python scripts/setup_bedrock_kb.py")
        print("  2. python scripts/deploy_lambda.py")
        print("  3. python app.py   → open http://localhost:5000")
    print()

if __name__ == "__main__":
    main()
