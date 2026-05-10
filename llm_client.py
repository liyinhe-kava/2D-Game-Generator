"""LLM API client with multi-provider support."""
import json
import config


class LLMClient:
    """Unified LLM client supporting OpenAI, Anthropic, and template-only mode."""

    def __init__(self):
        self.provider = config.LLM_PROVIDER
        self.model = config.LLM_MODEL
        self.api_key = config.LLM_API_KEY
        self.api_base = config.LLM_API_BASE
        self.enabled = bool(self.api_key)

    def chat(self, system_prompt: str, user_message: str,
             temperature: float = None, max_tokens: int = None) -> str:
        """Send a chat request and return the response text."""
        if not self.enabled:
            return ""

        temp = temperature or config.LLM_TEMPERATURE
        max_tok = max_tokens or config.LLM_MAX_TOKENS

        if self.provider == "anthropic":
            return self._chat_anthropic(system_prompt, user_message, temp, max_tok)
        else:
            return self._chat_openai(system_prompt, user_message, temp, max_tok)

    def _chat_openai(self, system_prompt: str, user_message: str,
                     temperature: float, max_tokens: int) -> str:
        from openai import OpenAI

        kwargs = {"api_key": self.api_key}
        if self.api_base:
            kwargs["base_url"] = self.api_base

        client = OpenAI(**kwargs)
        resp = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return resp.choices[0].message.content or ""

    def _chat_anthropic(self, system_prompt: str, user_message: str,
                        temperature: float, max_tokens: int) -> str:
        import anthropic

        kwargs = {"api_key": self.api_key}
        if self.api_base:
            kwargs["base_url"] = self.api_base

        client = anthropic.Anthropic(**kwargs)
        resp = client.messages.create(
            model=self.model,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return resp.content[0].text

    def reconfigure(self, provider: str = None, model: str = None,
                    api_key: str = None, api_base: str = None):
        """Update LLM settings at runtime without restart."""
        if provider is not None:
            self.provider = provider
        if model is not None:
            self.model = model
        if api_key is not None:
            self.api_key = api_key
        if api_base is not None:
            self.api_base = api_base
        self.enabled = bool(self.api_key)

    def get_config(self) -> dict:
        """Return current configuration (API key masked)."""
        return {
            "provider": self.provider,
            "model": self.model,
            "api_base": self.api_base,
            "enabled": self.enabled,
            "has_key": bool(self.api_key),
        }

    def chat_json(self, system_prompt: str, user_message: str) -> dict:
        """Send a chat request expecting JSON response."""
        full_prompt = f"{user_message}\n\nRespond with valid JSON only, no markdown fences."
        text = self.chat(system_prompt, full_prompt, temperature=0.3)
        if not text:
            return {}
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0]
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"raw": text}


# Singleton
llm = LLMClient()
