FROM python:3.11-slim
WORKDIR /app
COPY main.py /app/main.py
RUN python -m py_compile main.py
USER 10001:10001
CMD ["python", "-u", "main.py"]
