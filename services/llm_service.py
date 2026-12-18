"""
LLM Provider Abstraction Service.
Supports OpenAI, Google Gemini, and Anthropic Claude via unified interface,
with resilient timeouts and deterministic fallback.
"""
from typing import Optional, Dict, Any, List
import json
import logging
import requests

from config.settings import settings

logger = logging.getLogger("llm_service")


class LLMService:
    """Multi-provider LLM interface for analytical query parsing and narrative generation."""

    def __init__(self):
        self.openai_key = settings.OPENAI_API_KEY
        self.openai_model = settings.OPENAI_MODEL
        self.gemini_key = settings.GEMINI_API_KEY
        self.gemini_model = settings.GEMINI_MODEL
        self.anthropic_key = settings.ANTHROPIC_API_KEY
        self.anthropic_model = settings.ANTHROPIC_MODEL

    @property
    def is_configured(self) -> bool:
        """Check if any LLM API key is present."""
        return bool(self.openai_key or self.gemini_key or self.anthropic_key)

    @property
    def active_provider(self) -> str:
        """Return primary active LLM provider name."""
        if self.openai_key:
            return "OpenAI"
        if self.gemini_key:
            return "Gemini"
        if self.anthropic_key:
            return "Anthropic"
        return "None (Offline Deterministic)"

    def complete(self, prompt: str, system_prompt: Optional[str] = None, max_tokens: int = 500) -> Optional[str]:
        """
        Execute completion with available provider. Returns None if unconfigured or on failure.
        """
        if not self.is_configured:
            return None

        # 1. Try OpenAI
        if self.openai_key:
            try:
                headers = {
                    "Authorization": f"Bearer {self.openai_key}",
                    "Content-Type": "application/json"
                }
                messages = []
                if system_prompt:
                    messages.append({"role": "system", "content": system_prompt})
                messages.append({"role": "user", "content": prompt})

                payload = {
                    "model": self.openai_model,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": 0.2
                }
                resp = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload, timeout=6)
                if resp.status_code == 200:
                    data = resp.json()
                    return data["choices"][0]["message"]["content"].strip()
            except Exception as e:
                logger.warning(f"OpenAI call failed: {e}")

        # 2. Try Gemini
        if self.gemini_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.gemini_model}:generateContent?key={self.gemini_key}"
                full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
                payload = {
                    "contents": [{"parts": [{"text": full_prompt}]}],
                    "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.2}
                }
                resp = requests.post(url, json=payload, timeout=6)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        return candidates[0]["content"]["parts"][0]["text"].strip()
            except Exception as e:
                logger.warning(f"Gemini call failed: {e}")

        # 3. Try Anthropic
        if self.anthropic_key:
            try:
                headers = {
                    "x-api-key": self.anthropic_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": self.anthropic_model,
                    "max_tokens": max_tokens,
                    "messages": [{"role": "user", "content": prompt}],
                    "system": system_prompt or "You are an expert AI data analyst."
                }
                resp = requests.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload, timeout=6)
                if resp.status_code == 200:
                    data = resp.json()
                    return data["content"][0]["text"].strip()
            except Exception as e:
                logger.warning(f"Anthropic call failed: {e}")

        return None

    def enhance_explanation(self, user_query: str, ground_truth_answer: str, evidence: str) -> str:
        """
        Optionally enhance deterministic ground truth computation with polished executive narrative.
        Always preserves the exact computed numbers from ground truth.
        """
        if not self.is_configured:
            return ground_truth_answer

        system_prompt = (
            "You are an executive data analyst. Given a user question and exact mathematical ground truth results, "
            "provide a concise, professional executive answer. Never change the numerical figures."
        )
        user_prompt = (
            f"User Question: {user_query}\n"
            f"Exact Mathematical Result: {ground_truth_answer}\n"
            f"Calculation Evidence: {evidence}\n\n"
            "Provide a crisp 2-3 sentence executive interpretation highlighting these exact numbers."
        )
        try:
            enhanced = self.complete(user_prompt, system_prompt=system_prompt, max_tokens=150)
            return enhanced if enhanced else ground_truth_answer
        except Exception:
            return ground_truth_answer
