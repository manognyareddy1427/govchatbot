from flask import Flask, request, jsonify, render_template
import boto3
import json
from config import (
    AWS_REGION, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY,
    KNOWLEDGE_BASE_ID, BEDROCK_MODEL_ARN,
    LAMBDA_FUNCTION_NAME, INVOKE_MODE
)

app = Flask(__name__)

# ── AWS session (only built when needed) ─────────────────────────────────────
def get_session():
    if AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY:
        return boto3.Session(
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION,
        )
    # Fall back to environment / instance profile
    return boto3.Session(region_name=AWS_REGION)


# ── Demo mode responses ───────────────────────────────────────────────────────
DEMO_RESPONSES = {
    "passport":   "To renew your passport, submit Form DS-82 if your current passport is less than 15 years old and was issued after age 16. Include your old passport, a new photo, and the renewal fee (~$130). Standard processing takes 6–8 weeks; expedited takes 2–3 weeks.",
    "license":    "To apply for a driving license: 1) Pass a written knowledge test. 2) Complete a vision screening. 3) Pass a road skills test. 4) Submit proof of identity and residency. 5) Pay the fee. Visit your local DMV to begin.",
    "vote":       "Register to vote at vote.gov or your local election office. You must be a U.S. citizen, meet residency requirements, and be 18+ by Election Day. Deadlines vary by state.",
    "tax":        "Pay federal taxes online at IRS.gov using Direct Pay (free) or EFTPS. For state taxes, visit your state's Department of Revenue website. Always save your confirmation number.",
    "benefit":    "Social benefits include SNAP (food assistance), Medicaid, Social Security, and housing assistance. Eligibility depends on income and household size. Apply at benefits.gov.",
    "birth":      "To get a birth certificate, contact the vital records office in the state where you were born. You'll need a valid photo ID and a small fee (~$10–$30). Many states allow online ordering.",
    "business":   "To get a business license: 1) Choose your business structure. 2) Register with your state. 3) Apply for an EIN at IRS.gov. 4) Obtain local permits from your city/county office.",
    "default":    "I'm currently running in demo mode. To connect to live government data, fill in your AWS credentials in the .env file and set INVOKE_MODE=direct. I can still answer common questions about passports, licenses, taxes, benefits, and more — just ask!",
}

def demo_response(message: str) -> str:
    msg = message.lower()
    if "passport"  in msg: return DEMO_RESPONSES["passport"]
    if "license"   in msg or "driving" in msg: return DEMO_RESPONSES["license"]
    if "vote"      in msg or "register" in msg: return DEMO_RESPONSES["vote"]
    if "tax"       in msg: return DEMO_RESPONSES["tax"]
    if "benefit"   in msg or "social"  in msg: return DEMO_RESPONSES["benefit"]
    if "birth"     in msg or "certificate" in msg: return DEMO_RESPONSES["birth"]
    if "business"  in msg: return DEMO_RESPONSES["business"]
    return DEMO_RESPONSES["default"]


# ── Direct Bedrock call ───────────────────────────────────────────────────────
def invoke_direct(user_message: str) -> str:
    client = get_session().client("bedrock-agent-runtime", region_name=AWS_REGION)
    response = client.retrieve_and_generate(
        input={"text": user_message},
        retrieveAndGenerateConfiguration={
            "type": "KNOWLEDGE_BASE",
            "knowledgeBaseConfiguration": {
                "knowledgeBaseId": KNOWLEDGE_BASE_ID,
                "modelArn": BEDROCK_MODEL_ARN,
                "retrievalConfiguration": {
                    "vectorSearchConfiguration": {"numberOfResults": 5}
                },
                "generationConfiguration": {
                    "promptTemplate": {
                        "textPromptTemplate": (
                            "You are a helpful government services assistant. "
                            "Answer clearly and concisely using the context below. "
                            "If unsure, politely suggest contacting the relevant department.\n\n"
                            "$search_results$\n\nQuestion: $query$\n\nAnswer:"
                        )
                    }
                },
            },
        },
    )
    return response["output"]["text"]


# ── Lambda call ───────────────────────────────────────────────────────────────
def invoke_via_lambda(user_message: str) -> str:
    client = get_session().client("lambda", region_name=AWS_REGION)
    payload = json.dumps({"message": user_message})
    response = client.invoke(
        FunctionName=LAMBDA_FUNCTION_NAME,
        InvocationType="RequestResponse",
        Payload=payload.encode("utf-8"),
    )
    result = json.loads(response["Payload"].read())
    if result.get("statusCode") == 200:
        return json.loads(result.get("body", "{}")).get("response", "No response.")
    return json.loads(result.get("body", "{}")).get("error", "Lambda error.")


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html", mode=INVOKE_MODE)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400
    try:
        if INVOKE_MODE == "demo":
            answer = demo_response(user_message)
        elif INVOKE_MODE == "lambda":
            answer = invoke_via_lambda(user_message)
        else:
            answer = invoke_direct(user_message)
        return jsonify({"response": answer})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/status")
def status():
    return jsonify({
        "mode": INVOKE_MODE,
        "region": AWS_REGION,
        "kb_configured": bool(KNOWLEDGE_BASE_ID),
        "credentials_set": bool(AWS_ACCESS_KEY_ID),
    })


if __name__ == "__main__":
    print(f"\n🚀 GovAssist running in [{INVOKE_MODE.upper()}] mode")
    print(f"   Open http://localhost:5000\n")
    app.run(debug=True, port=5000)
