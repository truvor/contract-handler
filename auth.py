import hmac
from functools import lru_cache
from typing import Optional

import httpx
import jwt
from fastapi import Depends, HTTPException, Security
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer

from config import settings

security = HTTPBearer()
internal_key_header = APIKeyHeader(name="X-Internal-Key", auto_error=False)

SUPABASE_ISSUER = f"https://{settings.SUPABASE_PROJECT_ID}.supabase.co/auth/v1"
JWKS_URL = f"{SUPABASE_ISSUER}/.well-known/jwks.json"
AUDIENCE = "authenticated"


@lru_cache()
def get_jwks():
    response = httpx.get(JWKS_URL, timeout=5.0)
    response.raise_for_status()
    return response.json()


def verify_jwt(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    return decode_supabase_jwt(credentials.credentials)


def decode_supabase_jwt(token: str) -> dict:
    try:
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")

        jwks = get_jwks()
        key = next(k for k in jwks["keys"] if k["kid"] == kid)

        public_key = jwt.algorithms.ECAlgorithm.from_jwk(key)

        payload = jwt.decode(
            token,
            public_key,
            algorithms=[settings.ALGORITHM],
            audience=AUDIENCE,
            issuer=SUPABASE_ISSUER,
        )

        return payload

    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")

    except jwt.InvalidTokenError as err:
        print(err)
        raise HTTPException(status_code=401, detail="Invalid token")


def is_valid_internal_key(provided: str) -> bool:
    expected = settings.CONTRACT_HANDLER_SECRET
    if not expected or not provided:
        return False
    return hmac.compare_digest(provided.encode(), expected.encode())


def verify_internal(
    internal_key: Optional[str] = Security(internal_key_header),
) -> dict:
    """Accept only the server-to-server secret.

    Used for contract endpoints, so a buyer's Supabase token can never mint a
    contract with arbitrary terms.
    """
    if internal_key is None or not is_valid_internal_key(internal_key):
        raise HTTPException(status_code=401, detail="Invalid internal key")
    return {"caller": "internal"}
