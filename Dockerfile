FROM python:3.14

RUN mkdir /ai_workstation

WORKDIR /ai_workstation

COPY requirements.txt .

RUN pip install -r requirements.txt

COPY /docker .

RUN ls
RUN pwd

RUN chmod a+x /docker/*.sh

#ENTRYPOINT ["gunicorn", "src.main:app", "--workers", "1", "--worker-class", "uvicorn.workers.UvicornWorker", "--bind=0.0.0.0:8086"]