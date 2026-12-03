"""Record full model messages and responses behind a replaceable API adapter."""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ChatAPI:
    def __init__(self, provider):
        self.provider = provider
        if provider == "openai":
            key = os.environ.get("OPENAI_API_KEY")
            if not key:
                raise ValueError("Set OPENAI_API_KEY to use the OpenAI provider")
            self.url = "https://api.openai.com/v1/chat/completions"
            self.headers = {"Authorization": f"Bearer {key}"}
        elif provider == "ollama":
            self.url = "http://127.0.0.1:11434/api/chat"
            self.headers = {}
        else:
            raise ValueError(f"Unknown provider {provider}")

    def complete(self, request):
        body = {key: value for key, value in request.items() if key != "provider"}
        query = Request(self.url, json.dumps(body).encode(),
                        {"Content-Type": "application/json", **self.headers})
        try:
            with urlopen(query, timeout=120) as response:
                return json.load(response)
        except HTTPError as error:
            raise ValueError(f"{self.provider} API returned HTTP {error.code}") from error
        except URLError as error:
            raise ValueError(f"Could not reach {self.provider}: {error.reason}") from error


class Recorded:
    def __init__(self, entries):
        self.calls = {entry["payload"]["step"]: entry["payload"]
                      for entry in entries if entry["event_type"] == "llm_call"}

    def response_for(self, step):
        if step not in self.calls:
            raise ValueError(f"No recorded LLM response for {step}")
        return self.calls[step]["response"]


def propose(ledger, client, step, request):
    try:
        response = (client.response_for(step) if isinstance(client, Recorded)
                    else client.complete(request))
    except (ValueError, OSError) as error:
        ledger.append("llm_error", {"step": step, "request": request,
                                    "error": type(error).__name__})
        raise
    ledger.append("llm_call", {"step": step, "request": request, "response": response})
    return response_message(response)["content"]


def response_message(response):
    if "message" in response:
        return response["message"]
    return response["choices"][0]["message"]