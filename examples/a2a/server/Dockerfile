FROM python:3.12-slim

RUN addgroup --system a2a && adduser --system --ingroup a2a a2a

WORKDIR /app
COPY requirements.txt sample_a2a_agent.py ./
RUN pip install --no-cache-dir -r requirements.txt

USER a2a
EXPOSE 8790

CMD ["python", "sample_a2a_agent.py", "--host", "0.0.0.0", "--port", "8790"]
