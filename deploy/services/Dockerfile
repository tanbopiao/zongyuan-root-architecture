FROM python:3.11-alpine
WORKDIR /app
COPY mock_service.py .
ENV SERVICE_PORT=8888
EXPOSE 8888
CMD ["python3", "mock_service.py"]
