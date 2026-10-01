FROM python:3.14

RUN mkdir /ai_workstation

WORKDIR /ai_workstation

COPY requirements.txt .

RUN pip install -r requirements.txt

COPY . .

RUN ls

RUN chmod a+x ./docker/app.sh
