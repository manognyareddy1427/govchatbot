"""
AWS Lambda handler for the Gov Chatbot.
Deployed as: gov-chatbot-handler
Runtime: Python 3.12
Env vars required:
  KNOWLEDGE_BASE_ID  — Bedrock Knowledge Base ID
  BEDROCK_MODEL_ARN  — Claude model ARN
  AWS_REGION         — e.g. us-east-1
"""
import os
import json
import boto3

KNOWLEDGE_BASE_ID = os.environ["KNOWLEDGE_BASE_ID"]
BEDROCK_MODEL_ARN = os.environ.get(
    "BEDROCK_MODEL_ARN",
    "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0",
)
REGION = os.environ.get("AWS_REGION", "us-east-1")

bedrock_agent = boto3.client("bedrock-agent-runtime", region_name=REGION)

SYSTEM_PROMPT = (
    "You are a helpful, professional government services assistant. "
    "Answer questions clearly and concisely based on the provided context. "
    "If you cannot find the answer, politely say so and suggest the user "
    "contact the relevant government department.\n\n"
    "$search_results$\n\nQuestion: $query$\n\nAnswer:"
)


def lambda_handler(event, context):
    try:
        # Support both direct invocation and API Gateway proxy
        if isinstance(event.get("body"), str):
            body = json.loads(event["body"])
        else:
            body = event

        user_message = body.get("message", "").strip()
        if not user_message:
            return _response(400, {"error": "Empty message"})

        answer = query_knowledge_base(user_message)
        return _response(200, {"response": answer})

    except Exception as e:
        print(f"ERROR: {e}")
        return _response(500, {"error": str(e)})


def query_knowledge_base(query: str) -> str:
    response = bedrock_agent.retrieve_and_generate(
        input={"text": query},
        retrieveAndGenerateConfiguration={
            "type": "KNOWLEDGE_BASE",
            "knowledgeBaseConfiguration": {
                "knowledgeBaseId": KNOWLEDGE_BASE_ID,
                "modelArn": BEDROCK_MODEL_ARN,
                "retrievalConfiguration": {
                    "vectorSearchConfiguration": {"numberOfResults": 5}
                },
                "generationConfiguration": {
                    "promptTemplate": {"textPromptTemplate": SYSTEM_PROMPT}
                },
            },
        },
    )
    return response["output"]["text"]


def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }
