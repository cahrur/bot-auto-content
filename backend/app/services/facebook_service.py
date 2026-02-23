"""
Facebook Service — Meta Graph API client.

OAuth flow, token exchange, publish to Page (text, link, photo).
Now accepts config from DB instead of env vars.
"""

from typing import Any, Dict, List, Optional

import httpx
import structlog

from app.security import redact_token

logger = structlog.get_logger()


class FacebookService:
    """Meta Graph API client for Facebook Page management."""

    def __init__(
        self,
        app_id: str = "",
        app_secret: str = "",
        redirect_uri: str = "",
        graph_version: str = "v21.0",
    ):
        self.graph_url = f"https://graph.facebook.com/{graph_version}"
        self.app_id = app_id
        self.app_secret = app_secret
        self.redirect_uri = redirect_uri

    async def exchange_code_for_token(self, code: str) -> str:
        """Exchange OAuth authorization code for a user access token."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.graph_url}/oauth/access_token",
                params={
                    "client_id": self.app_id,
                    "client_secret": self.app_secret,
                    "redirect_uri": self.redirect_uri,
                    "code": code,
                },
            )
            response.raise_for_status()
            data = response.json()
            token = data["access_token"]
            logger.info("fb_token_exchanged", token=redact_token(token))
            return token

    async def get_user_pages(self, user_token: str) -> List[Dict[str, str]]:
        """Get list of Facebook Pages the user manages."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.graph_url}/me/accounts",
                params={
                    "access_token": user_token,
                    "fields": "id,name,access_token",
                },
            )
            response.raise_for_status()
            data = response.json()
            pages = data.get("data", [])
            logger.info("fb_pages_fetched", count=len(pages))
            return pages

    async def publish_text_post(self, page_id: str, page_token: str, message: str) -> Dict[str, Any]:
        """Publish a text post to a Facebook Page."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.graph_url}/{page_id}/feed",
                data={
                    "message": message,
                    "access_token": page_token,
                },
            )
            response.raise_for_status()
            result = response.json()
            logger.info("fb_post_published", post_id=result.get("id"), page_id=page_id)
            return {
                "fb_post_id": result.get("id"),
                "http_status": response.status_code,
                "response": result,
            }

    async def publish_link_post(
        self, page_id: str, page_token: str, message: str, link: str
    ) -> Dict[str, Any]:
        """Publish a link post to a Facebook Page."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.graph_url}/{page_id}/feed",
                data={
                    "message": message,
                    "link": link,
                    "access_token": page_token,
                },
            )
            response.raise_for_status()
            result = response.json()
            logger.info("fb_link_post_published", post_id=result.get("id"), page_id=page_id)
            return {
                "fb_post_id": result.get("id"),
                "http_status": response.status_code,
                "response": result,
            }

    async def publish_photo_post(
        self,
        page_id: str,
        page_token: str,
        message: str,
        photo_url: Optional[str] = None,
        photo_data: Optional[bytes] = None,
    ) -> Dict[str, Any]:
        """Publish a photo post to a Facebook Page (URL or binary)."""
        async with httpx.AsyncClient(timeout=60.0) as client:
            if photo_url:
                response = await client.post(
                    f"{self.graph_url}/{page_id}/photos",
                    data={
                        "message": message,
                        "url": photo_url,
                        "access_token": page_token,
                    },
                )
            elif photo_data:
                response = await client.post(
                    f"{self.graph_url}/{page_id}/photos",
                    data={
                        "message": message,
                        "access_token": page_token,
                    },
                    files={"source": ("photo.jpg", photo_data, "image/jpeg")},
                )
            else:
                raise ValueError("Either photo_url or photo_data must be provided")

            response.raise_for_status()
            result = response.json()
            logger.info("fb_photo_published", post_id=result.get("id"), page_id=page_id)
            return {
                "fb_post_id": result.get("id"),
                "http_status": response.status_code,
                "response": result,
            }

    async def get_long_lived_token(self, short_token: str) -> Dict[str, Any]:
        """Exchange a short-lived token for a long-lived token (60 days)."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.graph_url}/oauth/access_token",
                params={
                    "grant_type": "fb_exchange_token",
                    "client_id": self.app_id,
                    "client_secret": self.app_secret,
                    "fb_exchange_token": short_token,
                },
            )
            response.raise_for_status()
            data = response.json()
            logger.info("fb_long_lived_token_obtained")
            return {
                "access_token": data["access_token"],
                "expires_in": data.get("expires_in"),
            }
