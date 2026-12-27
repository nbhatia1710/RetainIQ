FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 curl && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements.in pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN pip install --no-deps -e .
EXPOSE 8501 8000
CMD ["python", "-m", "streamlit", "run", "app/Home.py", "--server.address=0.0.0.0"]
