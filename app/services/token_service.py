from datetime import datetime, timezone

from cryptography.fernet import Fernet
from sqlalchemy.orm import Session

from app.config import settings


class TokenService:
    def __init__(self, encryption_key: str | None = None):
        key = encryption_key or settings.encryption_key
        if key:
            self.fernet = Fernet(key.encode())
        else:
            self.fernet = None

    def encrypt(self, plaintext: str) -> str:
        if not self.fernet:
            raise RuntimeError("Encryption key not configured")
        return self.fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        if not self.fernet:
            raise RuntimeError("Encryption key not configured")
        return self.fernet.decrypt(ciphertext.encode()).decode()

    def is_token_expired(self, expires_at: datetime) -> bool:
        return datetime.now(timezone.utc) >= expires_at.replace(tzinfo=timezone.utc)

    async def get_valid_token(self, account, db: Session) -> str:
        """Get a valid access token, refreshing if needed."""
        from app.services.linkedin_api import LinkedInAPIClient

        if not self.is_token_expired(account.token_expires_at):
            return self.decrypt(account.access_token_encrypted)

        # Try refresh token
        if account.refresh_token_encrypted:
            refresh_token = self.decrypt(account.refresh_token_encrypted)
            client = LinkedInAPIClient("")
            token_data = await client.refresh_access_token(refresh_token)

            account.access_token_encrypted = self.encrypt(token_data["access_token"])
            account.token_expires_at = datetime.fromtimestamp(
                datetime.now(timezone.utc).timestamp() + token_data["expires_in"],
                tz=timezone.utc,
            )
            if "refresh_token" in token_data:
                account.refresh_token_encrypted = self.encrypt(
                    token_data["refresh_token"]
                )
            db.commit()
            return token_data["access_token"]

        raise TokenExpiredError(
            "Access token expired and no refresh token available. Please re-authenticate."
        )


class TokenExpiredError(Exception):
    pass


token_service = TokenService()
