from collections.abc import Generator
from typing import Any, Optional

import httpx

from core.tools.builtin_tool.tool import BuiltinTool
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.errors import ToolInvokeError

TIKTOK_API_BASE = "https://business-api.tiktok.com/open_api/v1.3"


class UpdateCampaignStatusTool(BuiltinTool):
    def _invoke(
        self,
        user_id: str,
        tool_parameters: dict[str, Any],
        conversation_id: Optional[str] = None,
        app_id: Optional[str] = None,
        message_id: Optional[str] = None,
    ) -> Generator[ToolInvokeMessage, None, None]:
        access_token = self.runtime.credentials.get("access_token", "")
        advertiser_id = self.runtime.credentials.get("advertiser_id", "")

        campaign_ids_raw = tool_parameters.get("campaign_ids", "")
        operation_status = tool_parameters.get("operation_status", "")

        if not campaign_ids_raw:
            raise ToolInvokeError("Campaign IDs are required.")
        if operation_status not in ("ENABLE", "DISABLE"):
            raise ToolInvokeError("operation_status must be ENABLE or DISABLE.")

        campaign_ids = [i.strip() for i in campaign_ids_raw.split(",") if i.strip()]

        body = {
            "advertiser_id": advertiser_id,
            "campaign_ids": campaign_ids,
            "operation_status": operation_status,
        }

        try:
            response = httpx.post(
                f"{TIKTOK_API_BASE}/campaign/update_status/",
                headers={
                    "Access-Token": access_token,
                    "Content-Type": "application/json",
                },
                json=body,
                timeout=15,
            )
            data = response.json()
        except Exception as e:
            raise ToolInvokeError(f"TikTok API request failed: {e}")

        if data.get("code") != 0:
            raise ToolInvokeError(
                f"TikTok API error: {data.get('message', 'Unknown error')}"
            )

        action = "enabled" if operation_status == "ENABLE" else "paused"
        ids_str = ", ".join(campaign_ids)
        yield self.create_text_message(
            f"Successfully {action} {len(campaign_ids)} campaign(s): {ids_str}"
        )
        yield self.create_json_message({
            "updated_campaign_ids": campaign_ids,
            "operation_status": operation_status,
            "success": True,
        })
