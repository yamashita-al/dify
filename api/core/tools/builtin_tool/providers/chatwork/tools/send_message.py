from collections.abc import Generator
from typing import Any, Optional

import httpx

from core.tools.builtin_tool.tool import BuiltinTool
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.errors import ToolInvokeError

CHATWORK_API_BASE = "https://api.chatwork.com/v2"


class SendMessageTool(BuiltinTool):
    def _invoke(
        self,
        user_id: str,
        tool_parameters: dict[str, Any],
        conversation_id: Optional[str] = None,
        app_id: Optional[str] = None,
        message_id: Optional[str] = None,
    ) -> Generator[ToolInvokeMessage, None, None]:
        api_token = self.runtime.credentials.get("api_token", "")

        room_id = tool_parameters.get("room_id", "")
        body = tool_parameters.get("body", "")
        self_unread = tool_parameters.get("self_unread", False)

        if not room_id:
            raise ToolInvokeError("Room ID is required.")
        if not body:
            raise ToolInvokeError("Message body is required.")

        try:
            response = httpx.post(
                f"{CHATWORK_API_BASE}/rooms/{room_id}/messages",
                headers={"X-ChatWorkToken": api_token},
                data={
                    "body": body,
                    "self_unread": 1 if self_unread else 0,
                },
                timeout=15,
            )
            if response.status_code not in (200, 201):
                error_text = response.text
                raise ToolInvokeError(
                    f"Chatwork API error (HTTP {response.status_code}): {error_text}"
                )
            result = response.json()
        except ToolInvokeError:
            raise
        except Exception as e:
            raise ToolInvokeError(f"Failed to send Chatwork message: {e}")

        message_id_sent = result.get("message_id", "")
        yield self.create_text_message(
            f"Message sent successfully to room {room_id}. Message ID: {message_id_sent}"
        )
        yield self.create_json_message({
            "room_id": room_id,
            "message_id": message_id_sent,
            "success": True,
        })
