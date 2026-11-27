"""KIX Agent authentication, independent of tool registration."""

import httpx
from pydantic import BaseModel, Field, SecretStr, ValidationError, field_validator

from kix_mcp_server.api.errors import KixError
from kix_mcp_server.api.http import request_json
from kix_mcp_server.config import KixSettings


class AuthResponse(BaseModel):
    """A token is kept in memory only and never returned to the MCP client."""

    token: SecretStr = Field(validation_alias="Token", min_length=1)

    @field_validator("token")
    @classmethod
    def validate_token(cls, value: SecretStr) -> SecretStr:
        if any(ord(char) < 33 or ord(char) > 126 for char in value.get_secret_value()):
            raise ValueError("Invalid token characters")
        return value


async def login(client: httpx.AsyncClient, settings: KixSettings) -> SecretStr:
    """Create exactly one session. No automatic retries or credential logging."""
    data = await request_json(
        client,
        "POST",
        "auth",
        expected=201,
        json={
            "UserLogin": settings.username,
            "Password": settings.password.get_secret_value(),
            "UserType": "Agent",
        },
    )
    try:
        return AuthResponse.model_validate(data).token
    except ValidationError:
        raise KixError("KIX returned an invalid authentication response.") from None


async def logout(client: httpx.AsyncClient, token: SecretStr) -> None:
    """Delete only the current session, never tickets or other business objects."""
    await request_json(
        client,
        "DELETE",
        "session",
        expected=204,
        headers={"Authorization": f"Token {token.get_secret_value()}"},
    )
