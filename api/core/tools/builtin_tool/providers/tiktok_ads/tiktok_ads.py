from typing import Any

import httpx

from core.tools.builtin_tool.provider import BuiltinToolProviderController
from core.tools.errors import ToolProviderCredentialValidationError


class TikTokAdsProvider(BuiltinToolProviderController):
    def _validate_credentials(self, user_id: str, credentials: dict[str, Any]) -> None:
        access_token = credentials.get("access_token", "")
        advertiser_id = credentials.get("advertiser_id", "")

        if not access_token:
            raise ToolProviderCredentialValidationError("Access token is required.")
        if not advertiser_id:
            raise ToolProviderCredentialValidationError("Advertiser ID is required.")

        try:
            response = httpx.get(
                "https://business-api.tiktok.com/open_api/v1.3/campaign/get/",
                headers={"Access-Token": access_token},
                params={
                    "advertiser_id": advertiser_id,
                    "page_size": 1,
                },
                timeout=10,
            )
            data = response.json()
            code = data.get("code", -1)
            if code != 0:
                message = data.get("message", "Unknown error")
                raise ToolProviderCredentialValidationError(
                    f"TikTok Ads API validation failed: {message}"
                )
        except ToolProviderCredentialValidationError:
            raise
        except Exception as e:
            raise ToolProviderCredentialValidationError(
                f"Failed to connect to TikTok Ads API: {e}"
            )
