"""
AI Content Service — Viral/Engagement-focused content generation for FB Pro.

Optimized prompts for maximum likes, shares, and comments.
Supports any OpenAI-compatible API via configurable base URL.
"""

import json
import re
from typing import Any, Dict, List, Optional

import httpx
import structlog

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

PROMPT_VERSION = "v2.0-engagement"

# ---- Content Style Descriptions ----
CONTENT_STYLE_MAP = {
    "storytelling": "Cerita personal/relatable yang membangun koneksi emosional. Format: hook → cerita → pelajaran → CTA.",
    "tips_listicle": "Tips praktis dalam format list (3-7 poin). Format: hook → tips numbered → CTA.",
    "question": "Pertanyaan provokatif/relatable yang memancing komentar. Format: pertanyaan pembuka → konteks → ajakan diskusi.",
    "controversial": "Opini berani (tapi positif) yang memicu diskusi. Format: pernyataan kontroversial → argumen → tanya pendapat.",
    "motivation": "Konten motivasi/inspirasi yang bikin orang share. Format: quote/cerita inspiratif → pelajaran → CTA share.",
    "behind_the_scene": "Behind the scene/proses kerja yang membangun trust. Format: situasi real → proses → hasil → ajakan.",
}


class AIService:
    """Viral content generation specialist for Facebook Pro."""

    def __init__(
        self,
        base_url: str = "https://api.openai.com/v1",
        api_key: str = "",
        model: str = "gpt-4o-mini",
    ):
        self.base_url = base_url
        self.api_key = api_key
        self.model = model
        self.max_tokens = 2000
        self.temperature = 0.8  # Slightly creative for viral content

    async def generate_content(
        self,
        rules: List[Any],
        topic: Optional[str] = None,
        num_variants: int = 2,
    ) -> Dict[str, Any]:
        """
        Generate viral content variants based on content rules.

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
        """Build engagement-optimized system prompt from content rules."""
        banned = ", ".join(rule.banned_words) if rule.banned_words else "tidak ada"

        # Content style
        style = getattr(rule, "content_style", "storytelling") or "storytelling"
        style_desc = CONTENT_STYLE_MAP.get(style, CONTENT_STYLE_MAP["storytelling"])

        # Hook templates
        hooks = getattr(rule, "hook_template", None) or ""
        hook_section = ""
        if hooks.strip():
            hook_lines = [h.strip() for h in hooks.strip().split("\n") if h.strip()]
            hook_examples = "\n".join(f"  - \"{h}\"" for h in hook_lines[:5])
            hook_section = f"""
CONTOH HOOK PEMBUKA (gunakan sebagai inspirasi, variasikan):
{hook_examples}"""

        # Engagement CTA
        ctas = getattr(rule, "engagement_cta", None) or ""
        cta_section = ""
        if ctas.strip():
            cta_lines = [c.strip() for c in ctas.strip().split("\n") if c.strip()]
            cta_examples = "\n".join(f"  - \"{c}\"" for c in cta_lines[:5])
            cta_section = f"""
CONTOH CTA ENGAGEMENT (variasikan):
{cta_examples}"""

        return f"""Kamu adalah VIRAL CONTENT SPECIALIST untuk Facebook Pro.
Tujuan utama: membuat konten yang mendapat BANYAK LIKE, SHARE, dan COMMENT.

═══ BRAND DNA ═══
- Brand Voice: {rule.brand_voice or 'Authentic dan relatable'}
- Tone: {rule.tone}
- Produk/Jasa: {rule.products_description or 'General'}
- Target Audiens: {rule.target_persona or 'General audience'}
- Pain Points: {rule.pain_points or 'Tidak spesifik'}
- Bahasa: {rule.language}

═══ GAYA KONTEN ═══
Style: {style}
{style_desc}
{hook_section}
{cta_section}

═══ RUMUS KONTEN VIRAL FACEBOOK ═══
1. 🎣 HOOK (2 kalimat pertama) — HARUS bikin orang berhenti scroll
   - Gunakan angka, pertanyaan, atau pernyataan mengejutkan
   - Contoh: "3 kesalahan yang bikin bisnis kamu stuck", "Gue hampir nyerah..."
2. 📖 STORY/VALUE — Berikan value nyata atau cerita relatable
   - Tulis seperti ngobrol sama temen, bukan ceramah
   - Gunakan "gue/lo" atau "aku/kamu" tergantung tone
3. 🔥 TRIGGER — Buat orang INGIN berkomentar atau share
   - Tanya pendapat, minta vote, atau buat pernyataan yang bikin setuju/tidak setuju
4. 📣 CTA — Akhiri dengan ajakan SPESIFIK
   - Format CTA: {rule.cta_format or 'Flexible — tag teman, share, comment'}

═══ ATURAN WAJIB ═══
- Tulis seperti curhat/sharing, BUKAN iklan
- Panjang optimal: 150-500 karakter (sweet spot algoritma FB)
- Emoji: 2-4 per post (jangan berlebihan)
- Hashtag: MAKSIMAL 3 (FB bukan Instagram)
- PARAGRAF PENDEK — max 2 kalimat per paragraf, beri jarak antar paragraf
- Kata DILARANG: {banned}
- JANGAN buat klaim palsu, SARA, atau konten negatif
- Max panjang: {rule.max_caption_length} karakter"""

    def _build_user_prompt(self, rule, topic: Optional[str], num_variants: int) -> str:
        """Build the user prompt for content generation."""
        goal_map = {
            "awareness": "meningkatkan brand awareness — konten yang bikin orang kenal brand",
            "lead": "menghasilkan lead/prospek — konten yang bikin orang tertarik & DM/WA",
            "sales": "mendorong penjualan — konten yang bikin orang beli",
            "engagement": "MAXIMUM ENGAGEMENT — konten yang bikin orang like, comment, share",
        }
        goal_desc = goal_map.get(rule.posting_goal, goal_map["engagement"])

        topic_instruction = f'\nTopik spesifik: "{topic}"' if topic else ""
        style = getattr(rule, "content_style", "storytelling") or "storytelling"

        return f"""Buatkan {num_variants} variasi konten viral Facebook dengan tujuan: {goal_desc}.
Gaya konten: {style}{topic_instruction}

PENTING:
- Setiap variasi harus SANGAT BERBEDA satu sama lain (beda angle, beda hook)
- Setiap post HARUS punya hook yang kuat di 2 kalimat pertama
- Tulis caption yang natural, seperti postingan orang biasa (bukan brand)
- Gunakan line break untuk readability

Format output JSON (WAJIB):
{{
  "variants": [
    {{
      "message": "caption lengkap dengan hook, story, trigger, dan CTA. Gunakan line break (\\n) antar paragraf.",
      "hook_type": "tipe hook yang dipakai (question/number/statement/story)",
      "engagement_trigger": "elemen yang memancing engagement",
      "cta": "call to action spesifik",
      "hashtags": ["max3hashtag"],
      "estimated_engagement": "low/medium/high/viral",
      "notes": "catatan strategi (tidak dipublish)"
    }}
  ]
}}"""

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
