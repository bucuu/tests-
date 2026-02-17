import httpx

from app.config import settings


class LinkedInAPIClient:
    BASE_URL = "https://api.linkedin.com"
    OAUTH_URL = "https://www.linkedin.com/oauth/v2"
    API_VERSION = "202401"

    def __init__(self, access_token: str):
        self.access_token = access_token
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "LinkedIn-Version": self.API_VERSION,
            "X-Restli-Protocol-Version": "2.0.0",
            "Content-Type": "application/json",
        }

    async def get_user_profile(self) -> dict:
        """Fetch user profile via /v2/userinfo (OpenID Connect)."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.BASE_URL}/v2/userinfo",
                headers={"Authorization": f"Bearer {self.access_token}"},
            )
            resp.raise_for_status()
            return resp.json()

    async def create_text_post(
        self, author_urn: str, text: str, visibility: str = "PUBLIC"
    ) -> str:
        """Create a text post on LinkedIn. Returns the post URN."""
        payload = {
            "author": author_urn,
            "commentary": text,
            "visibility": visibility,
            "lifecycleState": "PUBLISHED",
            "distribution": {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": [],
            },
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/rest/posts",
                headers=self.headers,
                json=payload,
            )
            resp.raise_for_status()
            return resp.headers.get("x-restli-id", "")

    async def refresh_access_token(self, refresh_token: str) -> dict:
        """Refresh the access token using a refresh token."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.OAUTH_URL}/accessToken",
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "client_id": settings.linkedin_client_id,
                    "client_secret": settings.linkedin_client_secret,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            resp.raise_for_status()
            return resp.json()

    @staticmethod
    async def exchange_code_for_token(code: str) -> dict:
        """Exchange authorization code for access token."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://www.linkedin.com/oauth/v2/accessToken",
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": settings.linkedin_redirect_uri,
                    "client_id": settings.linkedin_client_id,
                    "client_secret": settings.linkedin_client_secret,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            resp.raise_for_status()
            return resp.json()
