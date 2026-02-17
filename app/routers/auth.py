import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.linkedin_account import LinkedInAccount
from app.services.linkedin_api import LinkedInAPIClient
from app.services.token_service import token_service

router = APIRouter(prefix="/auth", tags=["auth"])

LINKEDIN_AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
SCOPES = "openid email profile w_member_social"


@router.get("/login")
async def login(request: Request):
    """Redirect user to LinkedIn OAuth authorization page."""
    state = secrets.token_urlsafe(32)
    request.session["oauth_state"] = state

    params = {
        "response_type": "code",
        "client_id": settings.linkedin_client_id,
        "redirect_uri": settings.linkedin_redirect_uri,
        "scope": SCOPES,
        "state": state,
    }
    auth_url = f"{LINKEDIN_AUTH_URL}?{urlencode(params)}"
    return RedirectResponse(url=auth_url)


@router.get("/callback")
async def callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db),
):
    """Handle LinkedIn OAuth callback."""
    if error:
        raise HTTPException(status_code=400, detail=f"LinkedIn OAuth error: {error}")

    if not code or not state:
        raise HTTPException(status_code=400, detail="Missing code or state parameter")

    # Validate CSRF state
    stored_state = request.session.get("oauth_state")
    if not stored_state or state != stored_state:
        raise HTTPException(status_code=403, detail="Invalid OAuth state (CSRF check failed)")

    # Clear used state
    request.session.pop("oauth_state", None)

    # Exchange code for access token
    try:
        token_data = await LinkedInAPIClient.exchange_code_for_token(code)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to exchange code: {e}")

    access_token = token_data["access_token"]
    expires_in = token_data.get("expires_in", 5184000)  # Default 60 days

    # Fetch user profile
    client = LinkedInAPIClient(access_token)
    try:
        profile = await client.get_user_profile()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch profile: {e}")

    person_urn = f"urn:li:person:{profile['sub']}"

    # Encrypt tokens
    encrypted_access = token_service.encrypt(access_token)
    encrypted_refresh = None
    refresh_expires_at = None
    if "refresh_token" in token_data:
        encrypted_refresh = token_service.encrypt(token_data["refresh_token"])
        refresh_expires_in = token_data.get("refresh_token_expires_in", 31536000)
        refresh_expires_at = datetime.now(timezone.utc) + timedelta(seconds=refresh_expires_in)

    # Upsert account
    account = db.query(LinkedInAccount).filter_by(linkedin_person_urn=person_urn).first()
    if account:
        account.access_token_encrypted = encrypted_access
        account.refresh_token_encrypted = encrypted_refresh
        account.token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
        account.refresh_token_expires_at = refresh_expires_at
        account.display_name = profile.get("name", account.display_name)
        account.email = profile.get("email", account.email)
    else:
        account = LinkedInAccount(
            linkedin_person_urn=person_urn,
            display_name=profile.get("name"),
            email=profile.get("email"),
            access_token_encrypted=encrypted_access,
            refresh_token_encrypted=encrypted_refresh,
            token_expires_at=datetime.now(timezone.utc) + timedelta(seconds=expires_in),
            refresh_token_expires_at=refresh_expires_at,
        )
        db.add(account)

    db.commit()
    request.session["account_id"] = account.id

    return RedirectResponse(url="/", status_code=303)


@router.get("/logout")
async def logout(request: Request):
    """Clear session and redirect to login."""
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


@router.get("/status")
async def auth_status(request: Request, db: Session = Depends(get_db)):
    """Check if user is authenticated."""
    account_id = request.session.get("account_id")
    if not account_id:
        return {"authenticated": False}
    account = db.get(LinkedInAccount, account_id)
    if not account:
        return {"authenticated": False}
    return {
        "authenticated": True,
        "account_id": account.id,
        "display_name": account.display_name,
        "email": account.email,
    }
