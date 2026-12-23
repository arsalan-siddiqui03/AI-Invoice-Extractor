import os
import json
import re
import requests
from pydantic import ValidationError
from app.schemas.invoice import InvoiceCreate

LOCAL_LLM_URL = os.getenv("LOCAL_LLM_URL", "http://localhost:11434/api/generate")
LOCAL_MODEL_NAME = os.getenv("LOCAL_MODEL_NAME", "qwen2.5:3b")

def _clean_llm_json(raw_text: str) -> str:
    cleaned = re.sub(r"```(?:json)?|```", "", raw_text).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1:
        return cleaned[start : end + 1]
    return cleaned

def parse_invoice_with_local_llm(structured_text: str) -> InvoiceCreate:
    if not structured_text or not structured_text.strip():
        raise ValueError("LLM ko bhejne ke liye invoice text khali hai.")

    # Bade schema ke bajaye lightweight template (isliye AI 3x fast response dega)
    prompt = f"""
Extract invoice details from the text below into this exact JSON format.
Rules:
- Dates must be YYYY-MM-DD or null.
- Amounts must be numbers only (no currency symbols or commas).
- Return ONLY valid JSON.

JSON FORMAT:
{{
  "invoice_number": "string",
  "vendor_name": "string",
  "vendor_gstin": "string or null",
  "invoice_date": "YYYY-MM-DD or null",
  "due_date": "YYYY-MM-DD or null",
  "subtotal": 0.00,
  "tax_amount": 0.00,
  "total_amount": 0.00,
  "currency": "INR",
  "line_items": [
    {{
      "description": "string",
      "quantity": 1.0,
      "unit_price": 0.00,
      "total_price": 0.00
    }}
  ]
}}

INVOICE TEXT:
{structured_text[:4000]}
"""

    payload = {
        "model": LOCAL_MODEL_NAME,
        "prompt": prompt,
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.0,
            "num_ctx": 2048      # 8192 se 2048 kiya taaki laptop CPU par fast chale
        }
    }

    try:
        # Timeout 120 se badha kar 300 seconds kar diya
        response = requests.post(LOCAL_LLM_URL, json=payload, timeout=300)
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        raise RuntimeError(f"Local AI server ({LOCAL_LLM_URL}) se connect nahi ho paya.")
    except requests.exceptions.Timeout:
        raise RuntimeError("Local AI model ne response dene me bahut zyada time le liya (Timeout).")

    raw_output = response.json().get("response", "")
    cleaned_json_str = _clean_llm_json(raw_output)

    try:
        parsed_data = json.loads(cleaned_json_str)
        return InvoiceCreate(**parsed_data)
    except json.JSONDecodeError as e:
        raise ValueError(f"Local AI ne valid JSON nahi diya: {e}")
    except ValidationError as e:
        raise ValueError(f"Extracted data schema se match nahi hua: {e}")
