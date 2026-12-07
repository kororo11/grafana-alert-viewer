"""
설정 모듈.

- .env 파일에서 Grafana 접속 정보(GRAFANA_URL, NOC_SCRIPT3)를 읽는다.
- 요청마다 .env를 다시 읽으므로, .env를 수정해도 서버 재시작 없이 반영된다.
- Grafana 호출 시 공통으로 쓰는 헤더 생성과 오류 메시지 변환을 제공한다.
"""

import os

import requests
from dotenv import load_dotenv
from fastapi import HTTPException

ENV_PATH = ".env"

# 조회 조건: 알람 이름에 아래 단어가 모두 포함 (AND, 대소문자 무시)
TARGET_WORDS = ["Sangsangin-PRD", "DiskSpaceUtilization"]

load_dotenv(ENV_PATH)


def get_grafana_config() -> tuple[str, str]:
    """(GRAFANA_URL, NOC_SCRIPT3 토큰)을 반환한다. 값이 없으면 빈 문자열."""
    load_dotenv(ENV_PATH, override=True)
    url = os.getenv("GRAFANA_URL", "").strip().rstrip("/")
    token = os.getenv("NOC_SCRIPT3", "").strip()
    return url, token


def require_grafana_config() -> tuple[str, dict[str, str]]:
    """(base_url, 인증 헤더)를 반환한다. 설정이 비어 있으면 400 에러."""
    base_url, token = get_grafana_config()
    if not base_url or not token:
        raise HTTPException(
            status_code=400,
            detail="GRAFANA_URL 또는 NOC_SCRIPT3가 설정되지 않았습니다. .env 파일을 확인해 주세요.",
        )
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    return base_url, headers


def grafana_error_detail(exc: requests.RequestException) -> str:
    """requests 예외를 'HTTP 403 - Permissions denied' 같은 짧은 메시지로 바꾼다."""
    resp = getattr(exc, "response", None)
    if resp is not None:
        try:
            msg = resp.json().get("message")
        except ValueError:
            msg = None
        return f"HTTP {resp.status_code}" + (f" - {msg}" if msg else "")
    return str(exc)
