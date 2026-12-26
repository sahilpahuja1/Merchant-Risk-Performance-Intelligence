import pandas as pd, os
import numpy as np
from sqlalchemy import create_engine
from pydantic import BaseModel, Field
from typing import List, Literal
from google import genai
from google.genai import types, errors 
import json, time
import re
import csv, datetime
from dotenv import load_dotenv
load_dotenv()

def _require_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value

api_key = _require_env('GEMINI_API_KEY')

engine = create_engine(f"postgresql+psycopg2://postgres:{os.environ['PGPASSWORD']}@localhost:5432/merchant_risk")
scores = pd.read_sql("select * from merchant_risk_scores", engine)

def get_facts(merchant_id):
    r = scores[scores.merchant_id == merchant_id].iloc[0]
    return {
        "merchant_id": int(r.merchant_id),
        "category": r.category,
        "risk_score": round(float(r.risk_score), 1),
        "tier": str(r.tier),
        "top_driver": r.top_driver,
        "chargeback_rate_90d_pct": round(float(r.cb_rate_90), 2),
        "peer_avg_chargeback_rate_pct": round(float(r.cb_peer_avg), 2),
        "chargeback_change_vs_own_past_pp": round(float(r.cb_change_pp), 2),
        "decline_rate_90d_pct": round(float(r.dc_rate_90), 2),
        "decline_change_vs_own_past_pp": round(float(r.dc_change_pp), 2),
        "peer_avg_decline_rate_pct": round(float(r.dc_peer_avg), 2),
        "chargebacks_90d": int(r.cb_90),
        "declines_90d": int(r.dc_90),
        "transactions_90d": int(r.txn_90),
    }

class Brief(BaseModel):
    summary: str = Field(max_length=400)
    top_reasons: List[str] = Field(min_length=1, max_length=3)
    suggested_checks: List[str] = Field(min_length=1, max_length=3)
    confidence : Literal["low", "medium", "high"] 

client = genai.Client(api_key=api_key)
EMBED_MODEL = "gemini-embedding-001"
GEN_MODEL   = "gemini-3.5-flash-lite" 

chunks = [c.strip() for c in open("docs/risk_policy.md", encoding="utf-8").read().split("\n\n") if c.strip()]

def embed(texts, task):
    vecs = []
    for t in texts:
        out = client.models.embed_content(
            model=EMBED_MODEL,
            contents=t,                                   # one string per call
            config=types.EmbedContentConfig(task_type=task))
        vecs.append(out.embeddings[0].values)
        time.sleep(0.5)                                   # stay under free-tier rate limits
    return np.array(vecs)                                 # always 2D: (number of texts, 3072)

print("chunks:", len(chunks))
chunk_vecs = embed(chunks, "RETRIEVAL_DOCUMENT")
print("chunk_vecs shape:", chunk_vecs.shape)

# retrieval step of RAG
def get_policy(query, k=2):
    q = embed([query], "RETRIEVAL_QUERY")[0]
    sims = chunk_vecs @ q / (np.linalg.norm(chunk_vecs, axis=1) * np.linalg.norm(q))
    return [chunks[i] for i in sims.argsort()[::-1][:k]]
# retrieval step of RAG

SYSTEM = """You are a risk analyst's assistant. Use ONLY the facts and policy text provided.
Never invent numbers and never calculate new ones. Copy numbers exactly as given.
Never say a merchant is fraudulent; say the data indicates elevated risk.
If the tier is Low or the risk score is 0, say no significant risk signals and do not describe the merchant as elevated risk.
Return ONLY JSON with exactly these keys:
summary (string, max 400 characters),
top_reasons (list of 1 to 3 strings),
suggested_checks (list of 1 to 3 strings),
confidence ("low", "medium" or "high").
Confidence: count the events behind the top driver (declines for dc_ drivers, chargebacks otherwise). Fewer than 5 events means low; 5 or more (including exactly 5) means medium or high.
If the risk score is 0, the summary must say "no significant risk signals".
Explain the top driver first, using its own facts: for dc_ drivers use the decline facts, for cb_ drivers use the chargeback facts."""

# augmentation step of RAG
def make_prompt(facts, policy):
    return f"FACTS:\n{json.dumps(facts, indent=2)}\n\nPOLICY:\n"+"\n--\n".join(policy)
# augmentation step of RAG

def numbers_in(text):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))]

POLICY_NUMBERS = {3, 5, 7, 30, 45, 90, 180}

def validate_numbers(brief, facts, tol=0.051):
    allowed = [v for v in facts.values() if isinstance(v, (int, float))]
    allowed += [abs(v) for v in allowed]
    text = " ".join([brief.summary] + brief.top_reasons + brief.suggested_checks)
    bad = [n for n in numbers_in(text)
           if not any(abs(n - a) <= tol for a in allowed) and n not in POLICY_NUMBERS]
    return bad          # empty list means all numbers are real

def evidence_events(f):
    return f["declines_90d"] if f["top_driver"].startswith("dc_") else f["chargebacks_90d"]

def enforce_confidence(b, f):
    c = b["confidence"]
    b["confidence"] = "low" if evidence_events(f) < 5 else ("medium" if c == "low" else c)
    return b

def make_brief(merchant_id, max_tries=3):
    facts = get_facts(merchant_id)
    policy = get_policy(f"{facts['category']} {facts['top_driver']} escalation")
    feedback = ""
    for _ in range(max_tries):
        resp = client.models.generate_content(
            model = GEN_MODEL, contents = make_prompt(facts, policy)+feedback,
            config = types.GenerateContentConfig(
                system_instruction = SYSTEM,
                temperature = 0,
                response_mime_type = "application/json"
            )
        )
        try:
            brief = Brief.model_validate_json(resp.text)   #structure check
        except Exception as e:
            feedback = f"\n\nYour last answer was invalid: {e}. Fix it."
            continue
        bad = validate_numbers(brief, facts)    #number check
        if not bad:
            log(merchant_id, "ok")
            # return {"facts": facts, "brief": brief.model_dump(), "status": "ok"}
            return {"facts": facts, "brief": enforce_confidence(brief.model_dump(), facts), "status": "ok"}
        feedback = f"\n\nThese numbers are not in the facts: {bad}. Use only given numbers."
        time.sleep(1)
    log(merchant_id, "failed_validation")
    return {"facts": facts, "brief": None, "status": "failed_validation"}

def log(merchant_id, status):
    with open("ai_log.csv", "a", newline="") as f:
        csv.writer(f).writerow([datetime.datetime.now().isoformat(), merchant_id, status])

# result = make_brief(463)
# print(json.dumps(result, indent=2))

CACHE = "brief_cache.json"
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

KEYWORDS = {"cb_vs_peers": ["chargeback", "peer"], "cb_vs_self": ["chargeback", "past"],
            "dc_vs_peers": ["decline", "peer"], "dc_vs_self": ["decline", "past"],
            "volume_spike": ["volume"], "none": ["no significant"]}

def has(text, kw):
    return re.search(r"\b" + re.escape(kw), text) is not None

def make_brief_cached(mid):
    key = str(mid)
    if key not in cache:
        cache[key] = make_brief(mid)
        json.dump(cache, open(CACHE, "w"))
    return cache[key]

def run_tests(n_each=10):
    ids = []
    for t in ["High", "Medium", "Low"]:
        ids += scores[scores.tier.astype(str) == t].sample(n_each, random_state=1).merchant_id.tolist()
    for mid in ids:
        try:
            make_brief_cached(int(mid)); time.sleep(5)
        except errors.ClientError as e:
            if e.code == 429:
                print(f"Quota reached. {len(cache)} briefs saved. Rerun after the reset.")
                break
            raise
    rows = []
    for mid in ids:
        r = cache.get(str(int(mid)))
        if r is None:
            continue                                # not generated yet
        f, b = r["facts"], r["brief"]
        if b is None:
            rows.append(dict(merchant_id=mid, tier=f["tier"], generated=False)); continue
        text = " ".join([b["summary"]] + b["top_reasons"] + b["suggested_checks"]).lower()
        # evidence = f["declines_90d"] if f["top_driver"].startswith("dc_") else f["chargebacks_90d"]
        evidence = evidence_events(f)
        rows.append(dict(
            merchant_id=mid, tier=f["tier"], generated=True,
            # mentions_driver=f["top_driver"].lower() in text or f["top_driver"].split("_")[0] in text,
            mentions_driver = f["top_driver"] in text or any(has(text, k) for k in KEYWORDS.get(f["top_driver"], [])),
            no_fraud_claim=not re.search(r"\b(is|are) (a )?fraud(ulent)?\b|committing fraud", text),
            # confidence_ok=(b["confidence"] == "low") == (f["chargebacks_90d"] < 5)
            confidence_ok = (b["confidence"] == "low") == (evidence < 5)
            ))
    return pd.DataFrame(rows)

changed = 0
for r in cache.values():
    if r["brief"]:
        before = r["brief"]["confidence"]
        enforce_confidence(r["brief"], r["facts"])
        changed += before != r["brief"]["confidence"]
json.dump(cache, open(CACHE, "w"))
print("confidence corrected by rule:", changed, "of", len(cache))


if __name__ == "__main__":
    res = run_tests()
    cols = ["generated", "mentions_driver", "no_fraud_claim", "confidence_ok"]
    print(res.groupby("tier")[cols].mean().round(2))
    print(res[cols].mean().round(2))
    res.to_csv("ai_test_results.csv", index=False)
    bad = res[(~res.mentions_driver) | (~res.confidence_ok)]
    for mid in bad.merchant_id:
        r = cache[str(int(mid))]
        f = r["facts"]
        # print(mid, r["facts"]["tier"], r["facts"]["risk_score"], r["facts"]["top_driver"])
        print(mid, r["brief"]["confidence"], f["chargebacks_90d"], f["declines_90d"], f["top_driver"])
        print(r["brief"]["summary"] if r["brief"] else "no brief", "\n")