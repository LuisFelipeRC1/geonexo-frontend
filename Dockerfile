FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
COPY docker_wheels/torch-2.15.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl /tmp/wheels/
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && echo '0955c7e3446326293f48af18fad67872fa31dee5a36a87690eb9e5be8b465be3  /tmp/wheels/torch-2.15.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl' | sha256sum -c - \
    && pip install --no-cache-dir /tmp/wheels/torch-2.15.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl \
    && pip install --no-cache-dir -r requirements.txt \
    && apt-get purge -y --auto-remove git \
    && rm -rf /tmp/wheels \
    && rm -rf /var/lib/apt/lists/*
COPY *.py ./
COPY LICENSE ./
COPY .streamlit/config.toml .streamlit/config.toml
COPY frontend_premium/dist/component/ frontend_premium/dist/component/
COPY frontend_premium/streamlit_component/ frontend_premium/streamlit_component/
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
