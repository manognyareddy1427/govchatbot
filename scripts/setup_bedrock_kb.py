"""
One-time setup script: Creates S3 bucket, uploads sample docs,
creates a Bedrock Knowledge Base backed by that S3 bucket,
and starts an ingestion job.

Usage:
  python scripts/setup_bedrock_kb.py

Set these env vars (or edit defaults below):
  AWS_REGION, AWS_PROFILE, S3_BUCKET_NAME, KB_NAME, KB_ROLE_ARN
"""
import os
import time
import boto3
from botocore.exceptions import ClientError

REGION = os.getenv("AWS_REGION", "us-east-1")
PROFILE = os.getenv("AWS_PROFILE", "default")
BUCKET = os.getenv("S3_BUCKET_NAME", "your-gov-docs-bucket")
KB_NAME = os.getenv("KB_NAME", "gov-chatbot-kb")
# IAM role that Bedrock will assume to read S3 and write to OpenSearch
KB_ROLE_ARN = os.getenv("KB_ROLE_ARN", "arn:aws:iam::YOUR_ACCOUNT_ID:role/BedrockKBRole")
# Embedding model
EMBEDDING_MODEL = "amazon.titan-embed-text-v1"

session = boto3.Session(profile_name=PROFILE)
s3 = session.client("s3", region_name=REGION)
bedrock_agent = session.client("bedrock-agent", region_name=REGION)


# ── Step 1: Create S3 bucket ──────────────────────────────────────────────────
def create_bucket():
    try:
        if REGION == "us-east-1":
            s3.create_bucket(Bucket=BUCKET)
        else:
            s3.create_bucket(
                Bucket=BUCKET,
                CreateBucketConfiguration={"LocationConstraint": REGION},
            )
        # Block all public access
        s3.put_public_access_block(
            Bucket=BUCKET,
            PublicAccessBlockConfiguration={
                "BlockPublicAcls": True,
                "IgnorePublicAcls": True,
                "BlockPublicPolicy": True,
                "RestrictPublicBuckets": True,
            },
        )
        print(f"✅ S3 bucket created: {BUCKET}")
    except ClientError as e:
        if e.response["Error"]["Code"] in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
            print(f"ℹ️  Bucket already exists: {BUCKET}")
        else:
            raise


# ── Step 2: Upload sample government documents ────────────────────────────────
SAMPLE_DOCS = {
    "documents/passport_renewal.txt": (
        "Passport Renewal Guide\n\n"
        "To renew your passport, submit Form DS-82 if your passport is less than 15 years old "
        "and was issued after age 16. Include your most recent passport, a new passport photo, "
        "and the renewal fee. Processing takes 6-8 weeks; expedited service takes 2-3 weeks."
    ),
    "documents/driving_license.txt": (
        "Driving License Application\n\n"
        "To apply for a driving license: 1) Pass a written knowledge test. "
        "2) Complete a vision screening. 3) Pass a road skills test. "
        "4) Submit proof of identity, residency, and Social Security number. "
        "5) Pay the applicable fee. Visit your local DMV office to begin."
    ),
    "documents/voter_registration.txt": (
        "Voter Registration\n\n"
        "Register to vote online at vote.gov or at your local election office. "
        "You must be a U.S. citizen, meet your state's residency requirements, "
        "and be at least 18 years old on or before Election Day. "
        "Registration deadlines vary by state — check your state's requirements."
    ),
    "documents/tax_payments.txt": (
        "Online Tax Payments\n\n"
        "Pay federal taxes online at IRS.gov using Direct Pay (free), "
        "EFTPS (Electronic Federal Tax Payment System), or by debit/credit card. "
        "For state taxes, visit your state's Department of Revenue website. "
        "Keep your confirmation number as proof of payment."
    ),
}


def upload_documents():
    for key, content in SAMPLE_DOCS.items():
        s3.put_object(Bucket=BUCKET, Key=key, Body=content.encode("utf-8"))
        print(f"✅ Uploaded: s3://{BUCKET}/{key}")


# ── Step 3: Create Bedrock Knowledge Base ─────────────────────────────────────
def create_knowledge_base() -> str:
    response = bedrock_agent.create_knowledge_base(
        name=KB_NAME,
        description="Government services knowledge base backed by S3",
        roleArn=KB_ROLE_ARN,
        knowledgeBaseConfiguration={
            "type": "VECTOR",
            "vectorKnowledgeBaseConfiguration": {
                "embeddingModelArn": f"arn:aws:bedrock:{REGION}::foundation-model/{EMBEDDING_MODEL}"
            },
        },
        storageConfiguration={
            "type": "OPENSEARCH_SERVERLESS",
            "opensearchServerlessConfiguration": {
                "collectionArn": os.getenv("OPENSEARCH_COLLECTION_ARN", "YOUR_COLLECTION_ARN"),
                "vectorIndexName": "gov-chatbot-index",
                "fieldMapping": {
                    "vectorField": "embedding",
                    "textField": "text",
                    "metadataField": "metadata",
                },
            },
        },
    )
    kb_id = response["knowledgeBase"]["knowledgeBaseId"]
    print(f"✅ Knowledge Base created: {kb_id}")
    return kb_id


# ── Step 4: Add S3 as data source ─────────────────────────────────────────────
def create_data_source(kb_id: str) -> str:
    response = bedrock_agent.create_data_source(
        knowledgeBaseId=kb_id,
        name="gov-docs-s3",
        dataSourceConfiguration={
            "type": "S3",
            "s3Configuration": {
                "bucketArn": f"arn:aws:s3:::{BUCKET}",
                "inclusionPrefixes": ["documents/"],
            },
        },
        vectorIngestionConfiguration={
            "chunkingConfiguration": {
                "chunkingStrategy": "FIXED_SIZE",
                "fixedSizeChunkingConfiguration": {
                    "maxTokens": 512,
                    "overlapPercentage": 20,
                },
            }
        },
    )
    ds_id = response["dataSource"]["dataSourceId"]
    print(f"✅ Data source created: {ds_id}")
    return ds_id


# ── Step 5: Start ingestion job ───────────────────────────────────────────────
def start_ingestion(kb_id: str, ds_id: str):
    response = bedrock_agent.start_ingestion_job(
        knowledgeBaseId=kb_id,
        dataSourceId=ds_id,
    )
    job_id = response["ingestionJob"]["ingestionJobId"]
    print(f"✅ Ingestion job started: {job_id}")
    print("   Polling for completion...")

    while True:
        time.sleep(10)
        status_resp = bedrock_agent.get_ingestion_job(
            knowledgeBaseId=kb_id,
            dataSourceId=ds_id,
            ingestionJobId=job_id,
        )
        status = status_resp["ingestionJob"]["status"]
        print(f"   Status: {status}")
        if status in ("COMPLETE", "FAILED", "STOPPED"):
            break

    if status == "COMPLETE":
        print("✅ Ingestion complete — Knowledge Base is ready!")
    else:
        print(f"❌ Ingestion ended with status: {status}")

    return status


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n=== Gov Chatbot — Bedrock Knowledge Base Setup ===\n")
    create_bucket()
    upload_documents()
    kb_id = create_knowledge_base()
    ds_id = create_data_source(kb_id)
    start_ingestion(kb_id, ds_id)
    print(f"\n📋 Add this to your .env file:\n   KNOWLEDGE_BASE_ID={kb_id}\n")
