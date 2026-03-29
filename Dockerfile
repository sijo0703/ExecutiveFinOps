FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/
RUN python -m pip install --upgrade pip && \
    python -m pip install --no-cache-dir -r requirements.txt

COPY . /app/

EXPOSE 8080

CMD ["python", "-m", "streamlit.web.cli", "run", "app.py", "--server.port=8080", "--server.address=0.0.0.0", "--server.headless=true"]