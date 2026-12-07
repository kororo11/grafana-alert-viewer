"""
Grafana Alert Viewer 진입점.

- FastAPI 앱을 만들고 라우터를 등록한다.
- / 에서 static/index.html(단일 페이지 UI)을 서빙한다.

실행: uvicorn app:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.responses import FileResponse

import config  # noqa: F401  (.env 최초 로드)
import router_alerts

app = FastAPI(title="Grafana Alert Viewer")
app.include_router(router_alerts.router)


@app.get("/")
def serve_index():
    return FileResponse("static/index.html")
