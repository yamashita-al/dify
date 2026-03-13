import json
from collections.abc import Generator
from typing import Any, Optional

import httpx

from core.tools.builtin_tool.tool import BuiltinTool
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.errors import ToolInvokeError

TIKTOK_API_BASE = "https://business-api.tiktok.com/open_api/v1.3"


class GetCampaignsTool(BuiltinTool):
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

        status_filter = tool_parameters.get("status", "ALL")
        page_size = int(tool_parameters.get("page_size", 20))
        page_size = max(1, min(100, page_size))

        params: dict[str, Any] = {
            "advertiser_id": advertiser_id,
            "page_size": page_size,
            "fields": json.dumps([
                "campaign_id",
                "campaign_name",
                "status",
                "operation_status",
                "budget",
                "budget_mode",
                "objective_type",
            ]),
        }

        if status_filter != "ALL":
            params["primary_status"] = status_filter

        try:
            response = httpx.get(
                f"{TIKTOK_API_BASE}/campaign/get/",
                headers={"Access-Token": access_token},
                params=params,
                timeout=15,
            )
            data = response.json()
        except Exception as e:
            raise ToolInvokeError(f"TikTok API request failed: {e}")

        if data.get("code") != 0:
            raise ToolInvokeError(
                f"TikTok API error: {data.get('message', 'Unknown error')}"
            )

        campaigns = data.get("data", {}).get("list", [])
        total = data.get("data", {}).get("page_info", {}).get("total_number", 0)

        if not campaigns:
            yield self.create_text_message("No campaigns found.")
            return

        lines = [f"Total campaigns: {total}\n"]
        for c in campaigns:
            budget_mode = c.get("budget_mode", "")
            budget = c.get("budget", 0)
            budget_str = f"{budget} ({budget_mode})" if budget else "N/A"
            lines.append(
                f"- [{c.get('campaign_id')}] {c.get('campaign_name')}\n"
                f"  Status: {c.get('operation_status', c.get('status', 'N/A'))}\n"
                f"  Budget: {budget_str}\n"
                f"  Objective: {c.get('objective_type', 'N/A')}"
            )

        yield self.create_text_message("\n".join(lines))
        yield self.create_json_message({"campaigns": campaigns, "total": total})
