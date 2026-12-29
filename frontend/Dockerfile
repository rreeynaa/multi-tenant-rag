FROM python:3.12-slim
WORKDIR /srv
RUN pip install --no-cache-dir "streamlit>=1.40" "httpx>=0.27"
COPY app.py .
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
