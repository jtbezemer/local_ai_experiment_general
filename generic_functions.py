
import json
import os
import time
from typing import Any

import numpy as np
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import AzureOpenAI, OpenAI

try:
    import tiktoken
except Exception:
    tiktoken = None


def estimate_tokens(text: str) -> float:
    """Use a tokenizer when available; fallback to a rough approximation."""
    if text is None:
        return 0.0
    text = str(text).strip()
    if not text:
        return 0.0
    if tiktoken is None:
        return max(1.0, len(text.split()) * 1.3)
    try:
        encoding = tiktoken.get_encoding('cl100k_base')
        return float(len(encoding.encode(text)))
    except Exception:
        return max(1.0, len(text.split()) * 1.3)

# Deze functie probeert een JSON-object te extraheren uit een ruwe tekst
def extract_json_object(raw: str) -> dict[str, Any]:
    text = str(raw).strip()
    text = text.replace('```json', '').replace('```', '').strip()
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end != -1 and end > start:
        text = text[start:end + 1]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


def estimate_generation_latency(client, model_name: str, prompt: str, samples: int = 3, max_tokens: int | None = None, temperature: float | None = None):
    """Approximate llama-benchy's generation-latency adjustment.

    This samples a 1-token generation and measures the time until the first content chunk.
    We discard the warmup probe and average the remaining samples to estimate server-side
    latency that should be subtracted from TTFR to approximate prompt-processing time.
    """
    timings = []
    for i in range(samples + 1):
        start = time.perf_counter()
        request_kwargs = {'stream': True}
        if max_tokens is not None:
            request_kwargs['max_tokens'] = max_tokens
        if temperature is not None:
            request_kwargs['temperature'] = temperature

        response = client.chat.completions.create(
            model=model_name,
            messages=[{'role': 'user', 'content': prompt}],
            **request_kwargs,
        )
        first_content_ts = None
        for chunk in response:
            choices = getattr(chunk, 'choices', None)
            if not choices:
                continue
            delta = getattr(choices[0], 'delta', None)
            if delta is None:
                continue
            content = getattr(delta, 'content', None)
            if content:
                first_content_ts = time.perf_counter()
                break
        if first_content_ts is not None:
            timings.append(first_content_ts - start)
    if len(timings) <= 1:
        return 0.0
    return float(np.mean(timings[1:]))

def make_client(provider: str, endpoint: str | None = None, deployment: str | None = None):
    provider = provider.lower()
    if provider == 'vllm':
        endpoint = os.getenv('OPENAI_BASE_URL', 'http://localhost:8000/v1')
        api_key = os.getenv('OPENAI_API_KEY', 'EMPTY')
        deployment = os.getenv('MODEL_NAME', 'Qwen/Qwen3.5-2B')
        if not endpoint:
            raise ValueError('OPENAI_BASE_URL is empty for vLLM benchmarking.')
        client = OpenAI(
            base_url=endpoint,
            api_key=api_key,
        )
        return client, deployment

    if provider == 'dgx18':
        endpoint = os.getenv('OPENAI_BASE_URL', 'http://100.118.203.36:8001/v1')
        api_key = os.getenv('OPENAI_API_KEY', 'EMPTY')
        deployment = os.getenv('MODEL_NAME', 'gemma-4-26B-A4B-NVFP4')
        if not endpoint:
            raise ValueError('OPENAI_BASE_URL is empty for vLLM benchmarking.')
        client = OpenAI(
            base_url=endpoint,
            api_key=api_key,
        )
        return client, deployment

    if provider == 'dgx_glm':
        endpoint = os.getenv('DGX_GLM_BASE_URL', 'http://100.84.88.105:8000/v1')
        api_key = os.getenv('DGX_GLM_API_KEY', 'EMPTY')
        deployment = os.getenv('DGX_GLM_MODEL_NAME', 'GLM-5.3-Flash-NVFP4')
        if not endpoint:
            raise ValueError('DGX_GLM_BASE_URL is empty for vLLM benchmarking.')
        client = OpenAI(
            base_url=endpoint,
            api_key=api_key,
        )
        return client, deployment

    if provider == 'sglang':
        endpoint = os.getenv('SGLANG_BASE_URL', 'http://localhost:30000/v1')
        api_key = os.getenv('SGLANG_API_KEY', 'EMPTY')
        deployment = os.getenv('SGLANG_MODEL_NAME', 'Qwen/Qwen3.5-2B')
        if not endpoint:
            raise ValueError('SGLANG_BASE_URL is empty for SGLang benchmarking.')
        client = OpenAI(
            base_url=endpoint,
            api_key=api_key,
        )
        return client, deployment

    if provider == 'azure_openai':
        endpoint = os.getenv('AZURE_OPENAI_ENDPOINT')
        deployment = os.getenv('AZURE_OPENAI_DEPLOYMENT_NAME')

        if not endpoint or not deployment:
            raise ValueError('Set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_DEPLOYMENT_NAME before benchmarking Azure OpenAI.')
        api_version = os.getenv('AZURE_OPENAI_API_VERSION', '2024-10-21')

        token_provider = get_bearer_token_provider(
            DefaultAzureCredential(),
            'https://cognitiveservices.azure.com/.default',
        )
        client = AzureOpenAI(
            azure_endpoint=endpoint,
            azure_ad_token_provider=token_provider,
            api_version=api_version,
        )
        return client, deployment

    if provider == 'foundry':
        # Azure AI Foundry via het OpenAI-compatibele /openai/v1/ endpoint met Microsoft Entra ID.
        endpoint = endpoint or os.getenv('FOUNDRY_ENDPOINT', 'https://cjib-aif-westeurope-04.openai.azure.com/openai/v1/')
        if not deployment:
            raise ValueError('Geef een deployment op voor provider foundry.')
        token_provider = get_bearer_token_provider(
            DefaultAzureCredential(),
            'https://ai.azure.com/.default',
        )
        client = OpenAI(
            base_url=endpoint,
            api_key=token_provider,
        )
        return client, deployment

    if provider == 'vlam':
        endpoint = os.getenv('VLAM_API_URL', 'https://vlam-api.overheid-i.nl/v1')
        api_key = os.getenv('VLAM_API_KEY') or os.getenv('OPENAI_API_KEY')
        deployment = os.getenv('VLAM_MODEL_NAME', 'vlam-llm-medium-prepaid')
        if not endpoint:
            raise ValueError('VLAM_API_URL is empty.')
        if not api_key:
            raise ValueError('Set VLAM_API_KEY or OPENAI_API_KEY before benchmarking VLAM.')

        client = OpenAI(
            base_url=endpoint,
            api_key=api_key,
        )
        return client, deployment

    raise ValueError(f'Unknown provider: {provider}. Supported values are: vllm, dgx18, dgx_glm, sglang, azure_openai, foundry, vlam.')

def call_provider(
    client, 
    model_name: str, 
    prompt, 
    max_tokens: int | None = None, 
    temperature: float | None = None, 
    latency_offset_s: float = 0.0, 
    systeem_prompt: str | None = None,
    **kwargs
):
    """Align the timing semantics with llama-benchy.

    llama-benchy does not report a separate "thread pool queue" metric. The closest queue-like
    metric is the delay until the first response chunk arrives (TTFR). We therefore model the
    queue metric as the first-response delay rather than the local executor scheduling delay.

    - ttfr_s = first response chunk timestamp minus request start
    - e2e_ttft_s = first actual content token minus request start
    - est_ppt_s = ttfr_s - latency_offset_s
    """
    request_start = time.perf_counter()
    response_started_ts = None
    first_content_ts = None
    last_content_ts = None
    output_text = ''

    if systeem_prompt is None:
        systeem_prompt = "Je bent een behulpzame assistent die altijd duidelijke en nuttige antwoorden geeft."

    request_kwargs = {'stream': True, **kwargs}
    if max_tokens is not None:
        request_kwargs['max_tokens'] = max_tokens
    if temperature is not None:
        request_kwargs['temperature'] = temperature

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {'role': 'system', 'content': systeem_prompt},
            {'role': 'user', 'content': prompt}
        ],
        **request_kwargs,
    )

    for chunk in response:
        chunk_ts = time.perf_counter()
        if response_started_ts is None:
            response_started_ts = chunk_ts

        choices = getattr(chunk, 'choices', None)
        if not choices:
            continue
        delta = getattr(choices[0], 'delta', None)
        if delta is None:
            continue
        content = getattr(delta, 'content', None) if delta else None
        if content is None:
            continue

        if isinstance(content, list):
            content = ''.join(str(part) for part in content)
        content = str(content)
        if not content:
            continue

        if first_content_ts is None:
            first_content_ts = chunk_ts
        last_content_ts = chunk_ts
        output_text += content

    request_end = time.perf_counter()

    ttfr_s = (response_started_ts - request_start) if response_started_ts is not None else None
    e2e_ttft_s = (first_content_ts - request_start) if first_content_ts is not None else None
    est_ppt_s = (ttfr_s - latency_offset_s) if ttfr_s is not None else None
    queue_wait_s = ttfr_s

    return {
        'text': output_text,
        'queue_wait_s': queue_wait_s,
        'request_start_ts': request_start,
        'request_end_ts': request_end,
        'e2e_latency_s': request_end - request_start,
        'ttfr_s': ttfr_s,
        'e2e_ttft_s': e2e_ttft_s,
        'est_ppt_s': est_ppt_s,
        'generation_duration_s': (last_content_ts - first_content_ts) if first_content_ts is not None and last_content_ts is not None else 0.0,
        'output_tokens_est': estimate_tokens(output_text),
    }