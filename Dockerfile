# A small Linux computer with Python 3.11 and everything this project needs.
FROM python:3.11-slim
WORKDIR /app

# Packages first: Docker reuses this slow step until the requirements files change.
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt

# Then the project itself.
COPY . .

EXPOSE 8501
CMD ["python", "-m", "streamlit", "run", "app/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--server.fileWatcherType=poll"]
