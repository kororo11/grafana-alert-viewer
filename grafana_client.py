"""
Grafana API 클라이언트 (Grafana v7.3 Legacy Alerting).

- list_alerts: 알람 목록을 조회해 TARGET_WORDS 조건으로 필터링한다.
- set_alert_paused: 알람을 비활성화(pause) 또는 비활성화 해제(resume)한다.

Grafana 호출이 실패하면 FastAPI HTTPException(502)으로 바꿔 올린다.
"""

import requests
from fastapi import HTTPException

from config import TARGET_WORDS, grafana_error_detail, require_grafana_config


def list_alerts() -> dict:
    """이름에 TARGET_WORDS가 모두 포함된 알람을 상태와 무관하게 반환한다."""
    base_url, headers = require_grafana_config()

    try:
        resp = requests.get(
            f"{base_url}/api/alerts",
            params={"state": "all", "limit": 5000},
            headers=headers,
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Grafana 조회 실패: {grafana_error_detail(exc)}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Grafana 응답이 JSON 형식이 아닙니다.") from exc

    alerts = data if isinstance(data, list) else []
    words = [w.lower() for w in TARGET_WORDS]
    alerts = [a for a in alerts if all(w in (a.get("name") or "").lower() for w in words)]

    return {"condition": TARGET_WORDS, "total": len(alerts), "alerts": alerts}


def set_alert_paused(alert_id: int, paused: bool) -> dict:
    """POST /api/alerts/{id}/pause 로 알람을 비활성화(paused=True) 또는 해제(paused=False)한다."""
    base_url, headers = require_grafana_config()
    try:
        resp = requests.post(
            f"{base_url}/api/alerts/{alert_id}/pause",
            json={"paused": paused},
            headers=headers,
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        action = "비활성화" if paused else "비활성화 해제"
        raise HTTPException(
            status_code=502, detail=f"알람 {alert_id} {action} 실패: {grafana_error_detail(exc)}"
        ) from exc

    data = resp.json() if resp.content else {}
    return {"ok": True, "id": alert_id, "message": data.get("message", "완료"), "state": data.get("state")}
