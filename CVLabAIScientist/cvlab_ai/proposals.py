"""Build an experiment proposal independently of Flask or any device clients."""

import json
import os
import re
from pathlib import Path

MODELS = {"mini": "gpt-5.4-mini", "luna": "gpt-5.6-luna", "terra": "gpt-5.6-terra"}
REPORT_MODELS = {**MODELS, "astra": "gpt-6-astra"}


def make_client():
    if not os.getenv("OPENAI_API_KEY"):
        return None
    try:
        from openai import OpenAI
    except ImportError:
        return None
    return OpenAI()


def _parse_model_json(response_text):
    if not response_text:
        return None
    text = response_text.strip()
    # Remove markdown code fences if present
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
        text = text.strip()
    try:
        result = json.loads(text)
        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass
    return None


def propose_experiment(query, template_path, model_key):
    client = make_client()
    if client is None:
        return None
    template_path = Path(template_path)
    system_prompt = "You are a CVLab AI Scientist."
    if template_path.is_file():
        template = json.loads(template_path.read_text(encoding="utf-8"))
        try:
            template["context"]["USER_INPUT_BLOCK"]["USER_REQUIREMENTS"] = query
            system_prompt = json.dumps(template["context"], ensure_ascii=False)
        except KeyError:
            pass
    response = client.chat.completions.create(
        model=MODELS[model_key],
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": query},
        ],
    )
    return _parse_model_json(response.choices[0].message.content)
