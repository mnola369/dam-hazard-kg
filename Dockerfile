FROM python:3.11-slim

ARG FUSEKI_VERSION=6.3.0

# Java for Fuseki, curl to download Fuseki,
# and unzip for the compressed knowledge graph.
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        openjdk-21-jre-headless \
        curl \
        unzip && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python dependencies.
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Download Apache Jena command-line tools.
RUN curl -fL \
    "https://dlcdn.apache.org/jena/binaries/apache-jena-${FUSEKI_VERSION}.tar.gz" \
    -o /tmp/jena.tar.gz && \
    tar -xzf /tmp/jena.tar.gz -C /tmp && \
    mv "/tmp/apache-jena-${FUSEKI_VERSION}" /app/jena && \
    rm /tmp/jena.tar.gz

# Download Apache Jena Fuseki server.
RUN curl -fL \
    "https://dlcdn.apache.org/jena/binaries/apache-jena-fuseki-${FUSEKI_VERSION}.tar.gz" \
    -o /tmp/fuseki.tar.gz && \
    tar -xzf /tmp/fuseki.tar.gz -C /tmp && \
    mv "/tmp/apache-jena-fuseki-${FUSEKI_VERSION}" /app/fuseki && \
    rm /tmp/fuseki.tar.gz

# Application.
COPY backend /app/backend
COPY web /app/web

# Build the TDB2 database from the compressed full KG.
COPY DamHazardKG_full.zip /tmp/DamHazardKG_full.zip

RUN unzip /tmp/DamHazardKG_full.zip -d /tmp/kg && \
    mkdir -p /app/databases/damhazardkg && \
    /app/jena/bin/tdb2.tdbloader \
        --loc=/app/databases/damhazardkg \
        /tmp/kg/DamHazardKG_full.ttl && \
    rm -rf /tmp/kg /tmp/DamHazardKG_full.zip

COPY start.sh /app/start.sh
RUN chmod +x /app/start.sh

ENV PORT=10000
ENV PYTHONUNBUFFERED=1

EXPOSE 10000

CMD ["/app/start.sh"]   