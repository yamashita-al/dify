import datetime
from collections.abc import Generator
from typing import Any, Optional

import httpx

from core.tools.builtin_tool.tool import BuiltinTool
from core.tools.entities.tool_entities import ToolInvokeMessage
from core.tools.errors import ToolInvokeError

CHATWORK_API_BASE = "https://api.chatwork.com/v2"


class GetMessagesTool(BuiltinTool):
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
        force = tool_parameters.get("force", False)

        if not room_id:
            raise ToolInvokeError("Room ID is required.")

        try:
            response = httpx.get(
                f"{CHATWORK_API_BASE}/rooms/{room_id}/messages",
                headers={"X-ChatWorkToken": api_token},
                params={"force": 1 if force else 0},
                timeout=15,
            )
            if response.status_code == 204:
                yield self.create_text_message("No new messages.")
                yield self.create_json_message({"messages": [], "room_id": room_id})
                return
            if response.status_code != 200:
                raise ToolInvokeError(
                    f"Chatwork API error (HTTP {response.status_code}): {response.text}"
                )
            messages = response.json()
        except ToolInvokeError:
            raise
        except Exception as e:
            raise ToolInvokeError(f"Failed to get Chatwork messages: {e}")

        if not messages:
            yield self.create_text_message("No messages found.")
            yield self.create_json_message({"messages": [], "room_id": room_id})
            return

        lines = [f"Messages from room {room_id} ({len(messages)} messages):\n"]
        for msg in messages:
            account = msg.get("account", {})
            name = account.get("name", "Unknown")
            send_time = msg.get("send_time", 0)
            dt = datetime.datetime.fromtimestamp(send_time).strftime("%Y-%m-%d %H:%M:%S")
            body = msg.get("body", "")
            msg_id = msg.get("message_id", "")
            lines.append(f"[{dt}] {name} (ID:{msg_id}): {body}")

        yield self.create_text_message("\n".join(lines))
        yield self.create_json_message({"messages": messages, "room_id": room_id})
