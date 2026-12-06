# author: Jason

# starts with small image containing Python 3.14
FROM python:3.14-slim

# prevents Python from creating .pyc cache files
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# sets /app as the working directory.
WORKDIR /app

# copies the root dependencies file from the Docker build into /app
COPY requirements.txt .

# installs the listed python packages without keeping pip's downloaded cache in the image
RUN python -m pip install --no-cache-dir -r requirements.txt

# copes the projects src directory into /app/src
COPY src ./src

# ports the image may use. It doesn't publish them on your computer; Compose's ports settings do that
EXPOSE 8000 8002

# provides the default commande: run the gateway with univorn, listening on all container interfaces at port 8000. Compose can override this command for other services
CMD ["uvicorn", "src.gateway.main:app", "--host", "0.0.0.0", "--port", "8000"]
