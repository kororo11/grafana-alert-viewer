"""
알람 API 라우터 (/api/alerts).

- GET    /api/alerts               : 조회 조건(TARGET_WORDS)에 맞는 알람 목록
- POST   /api/alerts/{id}/pause    : 알람 비활성화
- POST   /api/alerts/{id}/resume   : 알람 비활성화 해제
- DELETE /api/alerts/{id}          : 알람 삭제 (대시보드에서 패널 제거)

실제 Grafana 호출은 grafana_client.py, grafana_dashboard.py에 위임한다.
"""

from fastapi import APIRouter

import grafana_client
import grafana_dashboard

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("")
def list_alerts():
    return grafana_client.list_alerts()


@router.post("/{alert_id}/pause")
def pause_alert(alert_id: int):
    return grafana_client.set_alert_paused(alert_id, True)


@router.post("/{alert_id}/resume")
def resume_alert(alert_id: int):
    return grafana_client.set_alert_paused(alert_id, False)


@router.delete("/{alert_id}")
def delete_alert(alert_id: int):
    return grafana_dashboard.delete_alert(alert_id)
