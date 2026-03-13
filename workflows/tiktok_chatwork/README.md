# TikTok広告 × Chatwork アラート・操作ワークフロー

## 概要

このディレクトリには2つのDifyワークフローDSLが含まれています。

| ファイル | 用途 |
|---|---|
| `tiktok_alert_workflow.yml` | TikTok広告指標を監視→しきい値超過でChatworkへ通知 |
| `chatwork_command_workflow.yml` | ChatworkのメッセージコマンドでTikTok広告を操作 |

---

## セットアップ

### 1. ツールプロバイダーの設定

Difyコンソール → **ツール** から以下を設定します。

#### TikTok Ads
- **Access Token**: TikTok Marketing API のアクセストークン
  → [TikTok For Business](https://business.tiktok.com/) > API管理から取得
- **Advertiser ID**: 広告主ID（TikTok広告マネージャーのURLで確認可能）

#### Chatwork
- **API Token**: ChatworkのAPIトークン
  → Chatwork設定 > APIトークン から取得

---

### 2. ワークフローのインポート

1. Difyコンソール → **スタジオ** → **+新しいアプリを作成**
2. **DSLファイルをインポート** を選択
3. `tiktok_alert_workflow.yml` または `chatwork_command_workflow.yml` をアップロード

---

## ワークフロー詳細

### A. TikTok広告アラート → Chatwork通知

**起動方法**: Dify APIを外部スケジューラー（cron等）から定期呼び出し

**入力パラメーター**:

| パラメーター | 説明 | デフォルト |
|---|---|---|
| `chatwork_room_id` | 通知先のChatworkルームID | 必須 |
| `threshold_spend` | 費用しきい値（円） | 10000 |
| `threshold_cpc` | CPCしきい値（円） | 500 |
| `threshold_ctr_min` | CTR最低しきい値（%） | 0.5 |
| `report_days` | 過去N日間のレポート | 1 |

**フロー**:
```
開始 → 日付範囲計算 → キャンペーン指標取得 → しきい値チェック
  → [アラートあり] → Chatworkへ通知 → 完了
  → [アラートなし] → 正常終了
```

**Chatwork通知例**:
```
[info][title]🚨 TikTok広告アラート[/title]
しきい値を超えたキャンペーンが検出されました。

[2024-01-15] 春のセールキャンペーン (ID: 1234567890)
  ⚠️ 費用: ¥12,500 (しきい値: ¥10,000)
  ⚠️ CPC: ¥650.0 (しきい値: ¥500.0)
  📊 インプレッション: 45,000 | クリック: 320 | 費用: ¥12,500

対応が必要な場合はChatworkコマンドで操作できます：
/tiktok pause 1234567890 - 停止
/tiktok enable 1234567890 - 再開
/tiktok budget 1234567890 8000 - 予算変更
[/info]
```

**スケジューリング例（cron + Dify API）**:
```bash
# 毎日9時にアラートチェック
0 9 * * * curl -X POST https://your-dify-host/v1/workflows/run \
  -H "Authorization: Bearer YOUR_DIFY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "inputs": {
      "chatwork_room_id": "YOUR_ROOM_ID",
      "threshold_spend": "10000",
      "threshold_cpc": "500",
      "threshold_ctr_min": "0.5",
      "report_days": "1"
    },
    "response_mode": "blocking",
    "user": "scheduler"
  }'
```

---

### B. Chatworkコマンド → TikTok広告操作

**起動方法**: ChatworkのWebhook → Dify APIへ転送

**対応コマンド**:

| コマンド | 説明 | 例 |
|---|---|---|
| `/tiktok list` | キャンペーン一覧表示 | `/tiktok list` |
| `/tiktok pause [ID]` | キャンペーン停止 | `/tiktok pause 1234567890` |
| `/tiktok enable [ID]` | キャンペーン再開 | `/tiktok enable 1234567890` |
| `/tiktok budget [ID] [金額]` | 日次予算変更 | `/tiktok budget 1234567890 5000` |
| `/tiktok metrics [ID]` | 本日の指標確認 | `/tiktok metrics 1234567890` |

**フロー**:
```
Chatworkメッセージ受信 → コマンド解析 → ルーティング
  → list    → キャンペーン一覧取得
  → pause   → キャンペーン停止
  → enable  → キャンペーン再開
  → budget  → 予算変更
  → metrics → 指標取得
  → 不明    → ヘルプメッセージ送信
```

**Chatwork Webhook設定**:

ChatworkのWebhookを受信してDify APIへ転送するサーバーが必要です。

```python
# 簡易Webhookブリッジの例（Flask）
from flask import Flask, request, jsonify
import httpx

app = Flask(__name__)

DIFY_API_URL = "https://your-dify-host/v1/workflows/run"
DIFY_API_KEY = "YOUR_DIFY_WORKFLOW_API_KEY"

@app.route("/chatwork-webhook", methods=["POST"])
def chatwork_webhook():
    payload = request.json
    webhook_event = payload.get("webhook_event", {})

    body = webhook_event.get("body", "")
    room_id = str(webhook_event.get("room_id", ""))
    account = payload.get("webhook_event", {}).get("account", {})
    sender_name = account.get("name", "Unknown")

    # /tiktok コマンドのみ処理
    if "/tiktok" not in body:
        return jsonify({"status": "ignored"})

    response = httpx.post(
        DIFY_API_URL,
        headers={"Authorization": f"Bearer {DIFY_API_KEY}"},
        json={
            "inputs": {
                "message_body": body,
                "room_id": room_id,
                "sender_name": sender_name,
            },
            "response_mode": "blocking",
            "user": f"chatwork_{account.get('account_id', 'unknown')}",
        },
        timeout=60,
    )
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(port=5000)
```

---

## 取得できる指標

| 指標 | 説明 |
|---|---|
| `spend` | 費用（アカウント通貨） |
| `impressions` | インプレッション数 |
| `clicks` | クリック数 |
| `ctr` | クリック率（%） |
| `cpc` | クリック単価 |
| `cpm` | 1000インプレッションあたり費用 |
| `conversion` | コンバージョン数 |
| `cost_per_conversion` | コンバージョン単価 |

---

## ツール一覧

### TikTok Ads ツール

| ツール名 | 機能 |
|---|---|
| `get_campaigns` | キャンペーン一覧取得（ステータス・予算含む） |
| `get_campaign_metrics` | キャンペーン指標取得（期間指定） |
| `update_campaign_status` | キャンペーンの有効化・停止 |
| `update_campaign_budget` | キャンペーン予算の変更 |

### Chatwork ツール

| ツール名 | 機能 |
|---|---|
| `send_message` | ルームへのメッセージ送信 |
| `get_messages` | ルームのメッセージ取得 |
