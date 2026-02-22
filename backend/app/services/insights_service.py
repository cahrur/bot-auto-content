"""Insights Service — fetch post & page metrics from Facebook Graph API."""

import structlog
import httpx
from typing import Optional

logger = structlog.get_logger()

GRAPH_API_BASE = "https://graph.facebook.com"


class InsightsService:
    """Fetch insights from Facebook Graph API."""

    def __init__(self, api_version: str = "v21.0"):
        self.api_version = api_version
        self.base_url = f"{GRAPH_API_BASE}/{api_version}"

    async def get_post_insights(self, fb_post_id: str, page_access_token: str) -> dict:
        """Fetch metrics for a single published post."""
        metrics = {
            "impressions": 0, "reach": 0, "engaged_users": 0,
            "clicks": 0, "shares": 0, "comments": 0,
            "reactions_total": 0, "reactions_like": 0,
            "reactions_love": 0, "reactions_haha": 0,
            "reactions_wow": 0, "reactions_sad": 0, "reactions_angry": 0,
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            # 1. Fetch post insights (impressions, reach, engagement)
            try:
                insight_metrics = "post_impressions,post_impressions_unique,post_engaged_users,post_clicks,post_reactions_by_type_total"
                resp = await client.get(
                    f"{self.base_url}/{fb_post_id}/insights",
                    params={"metric": insight_metrics, "access_token": page_access_token},
                )
                if resp.status_code == 200:
                    data = resp.json().get("data", [])
                    for item in data:
                        name = item.get("name", "")
                        values = item.get("values", [{}])
                        value = values[0].get("value", 0) if values else 0

                        if name == "post_impressions":
                            metrics["impressions"] = value if isinstance(value, int) else 0
                        elif name == "post_impressions_unique":
                            metrics["reach"] = value if isinstance(value, int) else 0
                        elif name == "post_engaged_users":
                            metrics["engaged_users"] = value if isinstance(value, int) else 0
                        elif name == "post_clicks":
                            metrics["clicks"] = value if isinstance(value, int) else 0
                        elif name == "post_reactions_by_type_total":
                            if isinstance(value, dict):
                                metrics["reactions_like"] = value.get("like", 0)
                                metrics["reactions_love"] = value.get("love", 0)
                                metrics["reactions_haha"] = value.get("haha", 0)
                                metrics["reactions_wow"] = value.get("wow", 0)
                                metrics["reactions_sad"] = value.get("sad", 0)
                                metrics["reactions_angry"] = value.get("angry", 0)
                                metrics["reactions_total"] = sum(value.values())
                else:
                    logger.warning("insights_fetch_failed", post_id=fb_post_id, status=resp.status_code)
            except Exception as e:
                logger.error("insights_fetch_error", post_id=fb_post_id, error=str(e))

            # 2. Fetch comments and shares count from post object
            try:
                resp2 = await client.get(
                    f"{self.base_url}/{fb_post_id}",
                    params={
                        "fields": "shares,comments.summary(true)",
                        "access_token": page_access_token,
                    },
                )
                if resp2.status_code == 200:
                    post_data = resp2.json()
                    metrics["shares"] = post_data.get("shares", {}).get("count", 0)
                    metrics["comments"] = post_data.get("comments", {}).get("summary", {}).get("total_count", 0)
            except Exception as e:
                logger.warning("post_data_fetch_error", post_id=fb_post_id, error=str(e))

        return metrics

    @staticmethod
    def calculate_performance_score(metrics: dict) -> float:
        """
        Calculate a weighted performance score (0-100).
        Weights: reach(20%), engagement(30%), reactions(25%), shares(15%), comments(10%)
        """
        reach = metrics.get("reach", 0)
        engaged = metrics.get("engaged_users", 0)
        reactions = metrics.get("reactions_total", 0)
        shares = metrics.get("shares", 0)
        comments = metrics.get("comments", 0)

        if reach == 0:
            return 0.0

        engagement_rate = (engaged / reach) * 100 if reach > 0 else 0
        reaction_rate = (reactions / reach) * 100 if reach > 0 else 0
        share_rate = (shares / reach) * 100 if reach > 0 else 0
        comment_rate = (comments / reach) * 100 if reach > 0 else 0

        # Weighted score (normalized to ~0-100 range)
        score = (
            min(reach / 100, 20) +                # reach component (cap 20)
            min(engagement_rate * 3, 30) +         # engagement component (cap 30)
            min(reaction_rate * 5, 25) +           # reaction component (cap 25)
            min(share_rate * 15, 15) +             # share component (cap 15)
            min(comment_rate * 10, 10)             # comment component (cap 10)
        )

        return round(min(score, 100), 2)

    @staticmethod
    def calculate_engagement_rate(metrics: dict) -> float:
        reach = metrics.get("reach", 0)
        engaged = metrics.get("engaged_users", 0)
        return round((engaged / reach) * 100, 2) if reach > 0 else 0.0
