FROM python:3.12-alpine

ARG BUILD_VERSION=1.0.0
WORKDIR /app

COPY app.py auth.py .
COPY templates/ templates/
COPY static/ static/
COPY VERSION .

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8091

CMD ["python", "app.py"]