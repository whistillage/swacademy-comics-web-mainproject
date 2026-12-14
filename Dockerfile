# comics 사이트 이미지 (Streamlit). 데이터는 이미지에 넣지 않고 /data 로 연결한다 (COMICS_DATA_DIR).
# SPiKE 주소와 키, Claude 키는 환경 변수로 받는다: SPIKE_MCP_URL, SPIKE_AGENT_URL, SPIKE_KEY, ANTHROPIC_API_KEY,
# ANTHROPIC_WORKSPACE_ID. 켜는 법은 mySPiKE-demo 저장소의 compose.yaml 에 있다.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 COMICS_DATA_DIR=/data
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN useradd --create-home comics && mkdir -p /data && chown comics /data
USER comics

EXPOSE 8401
CMD ["streamlit", "run", "app.py", "--server.port", "8401", "--server.address", "0.0.0.0", "--server.headless", "true"]
