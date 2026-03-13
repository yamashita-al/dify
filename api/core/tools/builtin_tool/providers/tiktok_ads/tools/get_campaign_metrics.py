import json
from collections.abc import Generator
from typing import Any, Optional

import httpx

from core.tools.builtin_tool.tool import BuiltinTool
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.errors import ToolInvokeError

TIKTOK_API_BASE = "https://business-api.tiktok.com/open_api/v1.3"

DEFAULT_METRICS = [
    "spend",
    "impressions",
    "clicks",
    "ctr",
    "cpc",
    "cpm",
    "conversion",
    "cost_per_conversion",
]


class GetCampaignMetricsTool(BuiltinTool):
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

        start_date = tool_parameters.get("start_date", "")
        end_date = tool_parameters.get("end_date", "")
        campaign_ids_raw = tool_parameters.get("campaign_ids", "")
        metrics_raw = tool_parameters.get("metrics", ",".join(DEFAULT_METRICS))

        if not start_date or not end_date:
            raise ToolInvokeError("start_date and end_date are required.")

        metrics = [m.strip() for m in metrics_raw.split(",") if m.strip()]

        # Always include campaign dimensions
        dimensions = ["campaign_id", "campaign_name", "stat_time_day"]

        body: dict[str, Any] = {
            "advertiser_id": advertiser_id,
            "report_type": "BASIC",
            "data_level": "AUCTION_CAMPAIGN",
            "dimensions": dimensions,
            "metrics": metrics,
            "start_date": start_date,
            "end_date": end_date,
            "page_size": 100,
        }

        if campaign_ids_raw:
            ids = [i.strip() for i in campaign_ids_raw.split(",") if i.strip()]
            if ids:
                body["filters"] = [
                    {"field_name": "campaign_id", "filter_type": "IN", "filter_value": json.dumps(ids)}
                ]

        try:
            response = httpx.post(
                f"{TIKTOK_API_BASE}/report/integrated/get/",
                headers={
                    "Access-Token": access_token,
                    "Content-Type": "application/json",
                },
                json=body,
                timeout=30,
            )
            data = response.json()
        except Exception as e:
            raise ToolInvokeError(f"TikTok API request failed: {e}")

        if data.get("code") != 0:
            raise ToolInvokeError(
                f"TikTok API error: {data.get('message', 'Unknown error')}"
            )

        rows = data.get("data", {}).get("list", [])
        if not rows:
            yield self.create_text_message(
                f"No metrics data found for {start_date} to {end_date}."
            )
            return

        lines = [f"Campaign Metrics ({start_date} ~ {end_date})\n"]
        for row in rows:
            dims = row.get("dimensions", {})
            mets = row.get("metrics", {})
            campaign_name = dims.get("campaign_name", dims.get("campaign_id", "Unknown"))
            date = dims.get("stat_time_day", "")
            metric_parts = []
            for m in metrics:
                val = mets.get(m, "N/A")
                metric_parts.append(f"{m}: {val}")
            lines.append(
                f"- {campaign_name} ({date})\n  " + " | ".join(metric_parts)
            )

        yield self.create_text_message("\n".join(lines))
        yield self.create_json_message({"rows": rows, "start_date": start_date, "end_date": end_date})
