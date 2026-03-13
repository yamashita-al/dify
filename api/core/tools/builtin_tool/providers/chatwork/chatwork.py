from typing import Any

import httpx

from core.tools.builtin_tool.provider import BuiltinToolProviderController
from core.tools.errors import ToolProviderCredentialValidationError

CHATWORK_API_BASE = "https://api.chatwork.com/v2"


class ChatworkProvider(BuiltinToolProviderController):
    def _validate_credentials(self, user_id: str, credentials: dict[str, Any]) -> None:
        api_token = credentials.get("api_token", "")
        if not api_token:
            raise ToolProviderCredentialValidationError("Chatwork API token is required.")

        try:
            response = httpx.get(
                f"{CHATWORK_API_BASE}/me",
                headers={"X-ChatWorkToken": api_token},
                timeout=10,
            )
            if response.status_code == 401:
                raise ToolProviderCredentialValidationError(
                    "Invalid Chatwork API token. Please check your token."
                )
            if response.status_code != 200:
                raise ToolProviderCredentialValidationError(
                    f"Chatwork API validation failed with status {response.status_code}."
                )
        except ToolProviderCredentialValidationError:
            raise
        except Exception as e:
            raise ToolProviderCredentialValidationError(
                f"Failed to connect to Chatwork API: {e}"
            )
