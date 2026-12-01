# CTP 4 - Exercise 1b: find PII hidden in free text with Microsoft Presidio
import os
import re
from pathlib import Path

import pandas as pd
import psycopg2
from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_analyzer.predefined_recognizers import PhoneRecognizer
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

KIT_DIR = Path(os.environ.get("SHOPFAST_KIT_DIR", Path.home() / "Desktop/CTP 4/shopfast-kit"))
PG_PORT = int(os.environ.get("SHOPFAST_PG_PORT", "5432"))

nlp = NlpEngineProvider(nlp_configuration={"nlp_engine_name": "spacy",
                                           "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]}).create_engine()
analyzer = AnalyzerEngine(nlp_engine=nlp, supported_languages=["en"])

# TODO 2: Belgian and Spanish phone numbers
analyzer.registry.add_recognizer(PhoneRecognizer(supported_regions=["BE", "ES", "FR", "DE"]))

ALL_ENTITIES = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IBAN_CODE", "CREDIT_CARD", "DATE_TIME", "LOCATION"]
df = pd.read_csv(KIT_DIR / "data" / "support_tickets.csv", dtype=str).fillna("")

# first run (baseline, untuned)
hits = []
for _, row in df.iterrows():
    for col in ["message", "agent_notes"]:
        for r in analyzer.analyze(text=row[col], language="en", entities=ALL_ENTITIES, score_threshold=0.4):
            hits.append({"ticket_id": row["ticket_id"], "column": col, "entity": r.entity_type,
                         "text": row[col][r.start:r.end], "score": round(r.score, 2),
                         "start": r.start, "end": r.end})
hits = pd.DataFrame(hits)
hits.to_csv("pii_findings.csv", index=False)
print(hits.groupby(["column", "entity"]).size().to_string())

# TODO 3: precision of 20 DATE_TIME + 20 PERSON findings - see precision_annex_local.md

# TODO 4: entities per column - DATE_TIME is only noise in "message", drop it there
entities_by_column = {
    "message": ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IBAN_CODE", "CREDIT_CARD", "LOCATION"],
    "agent_notes": ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IBAN_CODE", "CREDIT_CARD", "DATE_TIME"],
}
score_threshold = 0.4

tuned = []
for _, row in df.iterrows():
    for col, entities in entities_by_column.items():
        for r in analyzer.analyze(text=row[col], language="en", entities=entities, score_threshold=score_threshold):
            tuned.append({"ticket_id": row["ticket_id"], "column": col, "entity": r.entity_type,
                          "text": row[col][r.start:r.end], "score": round(r.score, 2),
                          "start": r.start, "end": r.end})
tuned = pd.DataFrame(tuned)
tuned.to_csv("pii_findings_tuned.csv", index=False)
print(tuned.groupby(["column", "entity"]).size().to_string())

# TODO 5: redact with the Anonymizer -> support_tickets_redacted.csv
anonymizer = AnonymizerEngine()
operators = {
    "PERSON": OperatorConfig("replace", {"new_value": "<PERSON>"}),
    "EMAIL_ADDRESS": OperatorConfig("replace", {"new_value": "<EMAIL>"}),
    "PHONE_NUMBER": OperatorConfig("replace", {"new_value": "<PHONE>"}),
    "IBAN_CODE": OperatorConfig("replace", {"new_value": "<IBAN>"}),
    "CREDIT_CARD": OperatorConfig("replace", {"new_value": "<CARD>"}),
    "DATE_TIME": OperatorConfig("replace", {"new_value": "<DATE>"}),
    "LOCATION": OperatorConfig("replace", {"new_value": "<LOCATION>"}),
    "DEFAULT": OperatorConfig("replace", {"new_value": "<REDACTED>"}),
}

redacted = df.copy()
for col, entities in entities_by_column.items():
    new_col = []
    for _, row in df.iterrows():
        text = row[col]
        results = analyzer.analyze(text=text, language="en", entities=entities, score_threshold=score_threshold)
        anonymized = anonymizer.anonymize(text=text, analyzer_results=results, operators=operators)
        new_col.append(anonymized.text)
    redacted[col] = new_col

# Presidio's phone recognizer only flags numbers valid in a real numbering plan, so a few
# well-formed but fake numbers slip through - catch them with a plain regex pass.
phone_fallback = re.compile(r"(?:\+|00)\d{1,3}(?:[ .-]?\d){6,12}")
for col in entities_by_column:
    redacted[col] = redacted[col].map(lambda t: phone_fallback.sub("<PHONE>", t))

# drop tickets of customers already erased (Ex 4)
con = psycopg2.connect(host="localhost", port=PG_PORT, dbname="shopfast", user="shopfast_admin", password="shopfast_admin")
cur = con.cursor()
cur.execute("select ticket_id from raw.support_tickets")
live_ticket_ids = {row[0] for row in cur.fetchall()}
con.close()

redacted["ticket_id"] = redacted["ticket_id"].astype(str)
redacted = redacted[redacted["ticket_id"].isin(live_ticket_ids)]

redacted.to_csv("support_tickets_redacted.csv", index=False)
print(f"support_tickets_redacted.csv: {len(redacted)} rows")
