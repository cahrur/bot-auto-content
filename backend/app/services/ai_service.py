"""
AI Content Service — OpenAI-compatible content generation with guardrails.

Supports any OpenAI-compatible API via configurable base URL.
"""

import json
import re
from typing import Any, Dict, List, Optional

import httpx
import structlog

from app.config import get_settings

settings = get_settings()
logger = structlog.get_logger()

# ---- Regex Blacklist (SARA, spam, scam, etc.) ----
BLACKLIST_PATTERNS = [
    r"(?i)\b(pasti\s+untung|guaranteed\s+profit|dijamin\s+kaya)\b",
    r"(?i)\b(sara|rasis|diskriminasi|ujaran\s+kebencian)\b",
    r"(?i)\b(porn|xxx|adult\s+content)\b",
    r"(?i)\b(scam|penipuan|money\s+game|skema\s+ponzi)\b",
    r"(?i)\b(obat\s+kuat|viagra|perbesar)\b",
    r"(?i)\b(klaim\s+medis|menyembuhkan|obat\s+ajaib)\b",
]

PROMPT_VERSION = "v1.0"


class AIService:
    """OpenAI-compatible content generation with guardrails."""

    def __init__(self):
        self.base_url = settings.AI_BASE_URL
        self.api_key = settings.AI_API_KEY
        self.model = settings.AI_MODEL
        self.max_tokens = settings.AI_MAX_TOKENS
        self.temperature = settings.AI_TEMPERATURE

    async def generate_content(
        self,
        rules: List[Any],
        topic: Optional[str] = None,
        num_variants: int = 2,
    ) -> Dict[str, Any]:
        """
        Generate content variants based on content rules.

        Returns dict with: variants, model, prompt_version, temperature.
        """
        rule = rules[0]  # Use primary rule

        system_prompt = self._build_system_prompt(rule)
        user_prompt = self._build_user_prompt(rule, topic, num_variants)

        response = await self._call_api(system_prompt, user_prompt)
        parsed = self._parse_response(response)

        # Apply guardrails
        validated = []
        for variant in parsed.get("variants", []):
            if self._check_guardrails(variant.get("message", "")):
                validated.append(variant)
            else:
                logger.warning("content_blocked_by_guardrails", variant=variant["message"][:50])

        if not validated:
            raise ValueError("All generated variants were blocked by content guardrails")

        return {
            "variants": validated,
            "model": self.model,
            "prompt_version": PROMPT_VERSION,
            "temperature": self.temperature,
        }

    def _build_system_prompt(self, rule) -> str:
        """Build the system prompt from content rules."""
        banned = ", ".join(rule.banned_words) if rule.banned_words else "none"

        return f"""Kamu adalah content creator profesional untuk brand berikut:
- Brand Voice: {rule.brand_voice or 'Professional and engaging'}
- Tone: {rule.tone}
- Produk/Jasa: {rule.products_description or 'General business'}
- Target Persona: {rule.target_persona or 'General audience'}
- Pain Points: {rule.pain_points or 'Not specified'}
- Bahasa: {rule.language}
- Kata yang DILARANG: {banned}
- Format CTA: {rule.cta_format or 'Flexible'}
- Max panjang caption: {rule.max_caption_length} karakter

ATURAN KETAT:
1. JANGAN gunakan kata-kata yang dilarang
2. JANGAN buat klaim medis, keuangan yang berlebihan
3. JANGAN gunakan konten SARA, pornografi, atau scam
4. Setiap output HARUS dalam format JSON yang valid
5. JANGAN gunakan clickbait berlebihan"""

    def _build_user_prompt(self, rule, topic: Optional[str], num_variants: int) -> str:
        """Build the user prompt for content generation."""
        goal_map = {
            "awareness": "meningkatkan brand awareness",
            "lead": "menghasilkan lead/prospek",
            "sales": "mendorong penjualan",
            "engagement": "meningkatkan engagement (like, comment, share)",
        }
        goal_desc = goal_map.get(rule.posting_goal, "meningkatkan engagement")

        topic_instruction = f'\nTopik spesifik: "{topic}"' if topic else ""

        return f"""Buatkan {num_variants} variasi konten Facebook Page dengan tujuan: {goal_desc}.{topic_instruction}

Format output JSON (WAJIB):
{{
  "variants": [
    {{
      "message": "caption lengkap termasuk CTA",
      "cta": "call to action",
      "hashtags": ["hashtag1", "hashtag2"],
      "link": null,
      "notes": "catatan internal (tidak dipublish)"
    }}
  ]
}}

Pastikan setiap variasi UNIK dan tidak mirip satu sama lain."""

    async def _call_api(self, system_prompt: str, user_prompt: str) -> str:
        """Call the OpenAI-compatible API."""
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "max_tokens": self.max_tokens,
                    "temperature": self.temperature,
                    "response_format": {"type": "json_object"},
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    def _parse_response(self, raw_response: str) -> Dict[str, Any]:
        """Parse the JSON response from the AI."""
        try:
            return json.loads(raw_response)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw_response)
            if match:
                return json.loads(match.group(1))
            raise ValueError(f"Could not parse AI response as JSON: {raw_response[:200]}")

    def _check_guardrails(self, content: str) -> bool:
        """
        Check content against blacklist patterns.

        Returns True if content passes all guardrails.
        """
        for pattern in BLACKLIST_PATTERNS:
            if re.search(pattern, content):
                return False
        return True
