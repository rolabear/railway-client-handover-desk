FROM python:3.13-slim
WORKDIR /app
COPY app.py index.html style.css app.js ./
ENV PYTHONUNBUFFERED=1 DATA_DIR=/data
EXPOSE 8080
CMD ["python", "app.py"]
