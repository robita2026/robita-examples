FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin agent
WORKDIR /app
COPY sample_a2a_agent.py .
USER 10001
EXPOSE 8790
ENTRYPOINT ["python", "sample_a2a_agent.py", "--host", "0.0.0.0"]
