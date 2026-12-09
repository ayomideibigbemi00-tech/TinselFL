"""Verify who is calling the API.

Two modes, chosen with ``TINSEL_AUTH_MODE``:

- ``clerk`` (default): the request carries a Clerk session token in
  ``Authorization: Bearer <token>``. It is verified against Clerk's public keys
  at ``<TINSEL_CLERK_ISSUER>/.well-known/jwks.json`` (RS256, ``exp``, ``nbf``,
  ``iss`` and, when configured, ``azp``). Without ``TINSEL_CLERK_ISSUER`` every
  request is refused, so a misconfigured deployment fails closed.
- ``development``: the caller names themselves in ``X-Tinsel-Dev-User``. For
  local work and tests only; never enable it on a reachable server.

This module only proves identity. Which institution and role the caller may act
as is decided by the directory.
"""

import os
from dataclasses import dataclass
from functools import lru_cache

import jwt

DEVELOPMENT = "development"
CLERK = "clerk"


class AuthenticationError(Exception):
    """The caller could not be identified."""


@dataclass(frozen=True)
class Identity:
    provider: str
    subject: str
    display_name: str = ""
    email: str = ""


@lru_cache(maxsize=4)
def _jwks_client(jwks_url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(jwks_url, cache_keys=True)


class ClerkVerifier:
    """Verify Clerk session tokens without calling Clerk on every request."""

    def __init__(
        self,
        issuer: str,
        authorized_parties: tuple[str, ...] = (),
        jwks_client: jwt.PyJWKClient | None = None,
    ) -> None:
        self.issuer = issuer.rstrip("/")
        self.authorized_parties = authorized_parties
        self.jwks_client = jwks_client or _jwks_client(
            f"{self.issuer}/.well-known/jwks.json"
        )

    def verify(self, authorization: str | None) -> Identity:
        if not authorization or not authorization.startswith("Bearer "):
            raise AuthenticationError("Sign in required")

        token = authorization.removeprefix("Bearer ").strip()

        try:
            signing_key = self.jwks_client.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=self.issuer,
                options={"require": ["exp", "iat", "iss", "sub"]},
                leeway=5,
            )
        except jwt.PyJWTError as exc:
            raise AuthenticationError("Invalid or expired session") from exc

        authorized_party = claims.get("azp")

        if (
            self.authorized_parties
            and authorized_party is not None
            and authorized_party not in self.authorized_parties
        ):
            raise AuthenticationError("Token was issued for another site")

        return Identity(
            provider=CLERK,
            subject=claims["sub"],
            display_name=str(claims.get("name", "")),
            email=str(claims.get("email", "")),
        )


class DevelopmentVerifier:
    """Trust a user name in a header. Local development and tests only."""

    def verify(self, header_value: str | None) -> Identity:
        if not header_value or not header_value.strip():
            raise AuthenticationError("Sign in required (X-Tinsel-Dev-User)")

        name = header_value.strip()
        return Identity(provider=DEVELOPMENT, subject=name, display_name=name)


def auth_mode() -> str:
    mode = os.getenv("TINSEL_AUTH_MODE", CLERK).strip().lower()

    if mode not in (CLERK, DEVELOPMENT):
        raise AuthenticationError(f"Unknown TINSEL_AUTH_MODE: {mode}")

    return mode


def clerk_verifier() -> ClerkVerifier:
    issuer = os.getenv("TINSEL_CLERK_ISSUER", "").strip()

    if not issuer:
        raise AuthenticationError("Sign-in is not configured on this server")

    parties = tuple(
        party.strip()
        for party in os.getenv("TINSEL_CLERK_AUTHORIZED_PARTIES", "").split(",")
        if party.strip()
    )

    return ClerkVerifier(issuer, parties)
