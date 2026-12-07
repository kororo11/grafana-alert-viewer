"""
대시보드 패널 삭제 로직 (Grafana v7.3 Legacy Alerting).

Legacy Alerting에는 알람 삭제 API가 없다. 알람은 패널에 붙어 있으므로,
알람이 달린 패널을 대시보드 JSON에서 제거한 뒤 대시보드를 저장하는 방식으로 삭제한다.

- remove_panel: 패널 목록(접힌 row 내부 포함)에서 패널을 제거
- remove_panel_from_dashboard: 대시보드 JSON 전체(신/구 스키마)에서 패널을 제거
- delete_alert: 알람 ID로 대시보드를 찾아 패널을 제거하고 저장
"""

import requests
from fastapi import HTTPException

from config import grafana_error_detail, require_grafana_config


def remove_panel(panels: list[dict], panel_id: int) -> bool:
    """패널 목록(접힌 row 내부 포함)에서 panel_id 패널을 제거한다."""
    for i, panel in enumerate(panels):
        if panel.get("id") == panel_id:
            del panels[i]
            return True
        if isinstance(panel.get("panels"), list) and remove_panel(panel["panels"], panel_id):
            return True
    return False


def remove_panel_from_dashboard(dashboard: dict, panel_id: int) -> bool:
    """대시보드 JSON에서 panel_id 패널을 제거한다. 제거했으면 True."""
    if isinstance(dashboard.get("panels"), list) and remove_panel(dashboard["panels"], panel_id):
        return True
    # 구 스키마(rows[].panels[]) 대비
    for row in dashboard.get("rows") or []:
        if isinstance(row.get("panels"), list) and remove_panel(row["panels"], panel_id):
            return True
    return False


def delete_alert(alert_id: int) -> dict:
    """알람이 달린 패널을 대시보드에서 제거해 저장하는 방식으로 알람을 삭제한다."""
    base_url, headers = require_grafana_config()

    try:
        # 1) 알람 → DashboardId, PanelId
        resp = requests.get(f"{base_url}/api/alerts/{alert_id}", headers=headers, timeout=10)
        resp.raise_for_status()
        alert = resp.json()
        dashboard_id = alert.get("DashboardId", alert.get("dashboardId"))
        panel_id = alert.get("PanelId", alert.get("panelId"))
        alert_name = alert.get("Name", alert.get("name", ""))
        if dashboard_id is None or panel_id is None:
            raise HTTPException(status_code=502, detail="알람의 대시보드/패널 정보를 찾을 수 없습니다.")

        # 2) DashboardId → dashboardUid (단건 API에는 UID가 없음)
        resp = requests.get(
            f"{base_url}/api/alerts",
            params={"dashboardId": dashboard_id, "panelId": panel_id, "state": "all"},
            headers=headers,
            timeout=10,
        )
        resp.raise_for_status()
        match = next((a for a in resp.json() if a.get("id") == alert_id), None)
        dashboard_uid = match.get("dashboardUid") if match else None
        if not dashboard_uid:
            raise HTTPException(status_code=502, detail="알람이 속한 대시보드 UID를 찾을 수 없습니다.")

        # 3) 대시보드 JSON 조회 후 패널 제거
        resp = requests.get(f"{base_url}/api/dashboards/uid/{dashboard_uid}", headers=headers, timeout=10)
        resp.raise_for_status()
        dash_data = resp.json()
        dashboard = dash_data["dashboard"]
        folder_id = dash_data.get("meta", {}).get("folderId", 0)

        if not remove_panel_from_dashboard(dashboard, panel_id):
            raise HTTPException(
                status_code=404, detail=f"대시보드에서 패널 #{panel_id}를 찾을 수 없습니다."
            )

        # 4) 저장 (Grafana 저장 API는 POST /api/dashboards/db). version 유지 + overwrite=False로 동시 수정 충돌 방지
        resp = requests.post(
            f"{base_url}/api/dashboards/db",
            json={
                "dashboard": dashboard,
                "folderId": folder_id,
                "overwrite": False,
                "message": f"Alert Viewer: 알람 {alert_id} ({alert_name}) 삭제 - 패널 #{panel_id} 제거",
            },
            headers=headers,
            timeout=15,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=502, detail=f"알람 {alert_id} 삭제 실패: {grafana_error_detail(exc)}"
        ) from exc

    return {
        "ok": True,
        "id": alert_id,
        "message": f"대시보드 '{dashboard.get('title', dashboard_uid)}'에서 패널 #{panel_id}를 제거해 알람을 삭제했습니다.",
    }
