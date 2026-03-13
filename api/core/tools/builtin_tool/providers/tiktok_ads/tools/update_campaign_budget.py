from collections.abc import Generator
from typing import Any, Optional

import httpx

from core.tools.builtin_tool.tool import BuiltinTool
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.errors import ToolInvokeError

TIKTOK_API_BASE = "https://business-api.tiktok.com/open_api/v1.3"


class UpdateCampaignBudgetTool(BuiltinTool):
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

        campaign_id = tool_parameters.get("campaign_id", "")
        budget = tool_parameters.get("budget")
        budget_mode = tool_parameters.get("budget_mode", "BUDGET_MODE_DAY")

        if not campaign_id:
            raise ToolInvokeError("Campaign ID is required.")
        if budget is None or float(budget) <= 0:
            raise ToolInvokeError("Budget must be a positive number.")

        body = {
            "advertiser_id": advertiser_id,
            "campaign_id": campaign_id,
            "budget": float(budget),
            "budget_mode": budget_mode,
        }

        try:
            response = httpx.post(
                f"{TIKTOK_API_BASE}/campaign/update/",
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

        mode_label = "Daily" if budget_mode == "BUDGET_MODE_DAY" else "Lifetime"
        yield self.create_text_message(
            f"Successfully updated {mode_label} budget to {budget} for campaign {campaign_id}."
        )
        yield self.create_json_message({
            "campaign_id": campaign_id,
            "budget": float(budget),
            "budget_mode": budget_mode,
            "success": True,
        })
