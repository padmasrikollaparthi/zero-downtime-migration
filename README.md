# Zero-Downtime Migration Project

This project demonstrates a zero-downtime migration of data from a legacy database to a microservice-based system using **Kafka**, **Debezium**, and **PostgreSQL**.

---

## Architecture

- **Legacy DB**: PostgreSQL (source)
- **Microservice DB**: PostgreSQL (target)
- **Kafka**: Message broker for change data capture (CDC)
- **Zookeeper**: Kafka coordination
- **Debezium Connect**: Captures DB changes and publishes to Kafka topics
- **Microservices**:
  - Gateway
  - CDC Consumer
  - Legacy Service
  - Micro Service

---

## Prerequisites

- Docker and Docker Compose installed
- Minimum 4GB RAM recommended
- Internet connection to pull Docker images

---

## Setup Steps

### 1. Create Docker Network

```bash
docker network create zdm-net
2. Start Zookeeper
docker run -d --name zookeeper --network zdm-net -p 2181:2181 zookeeper:3.8
3. Start Kafka
docker run -d --name kafka --network zdm-net -p 9092:9092 \
  -e KAFKA_BROKER_ID=1 \
  -e KAFKA_ZOOKEEPER_CONNECT=zookeeper:2181 \
  -e KAFKA_LISTENERS=PLAINTEXT://0.0.0.0:9092 \
  -e KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://kafka:9092 \
  -e KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR=1 \
  confluentinc/cp-kafka:7.5.1
4. Start Debezium Connect
docker run -d --name connect --network zdm-net -p 8084:8083 \
  -e BOOTSTRAP_SERVERS=kafka:9092 \
  -e GROUP_ID="1" \
  -e CONFIG_STORAGE_TOPIC="connect-configs" \
  -e OFFSET_STORAGE_TOPIC="connect-offsets" \
  -e STATUS_STORAGE_TOPIC="connect-status" \
  debezium/connect:2.3
5. Start Databases
docker start legacy_db micro_db
6. Start Microservices
docker start zero-downtime-migration-gateway-1 \
             zero-downtime-migration-cdc_consumer-1 \
             zero-downtime-migration-legacy_service-1 \
             zero-downtime-migration-micro_service-1
Verify Setup
Kafka Topics
docker exec -it kafka kafka-topics --bootstrap-server kafka:9092 --list

Expected topics:

__consumer_offsets

connect-configs

connect-offsets

connect-status

Testing Flow

Insert or update records in legacy_db.

Observe that CDC consumer captures the changes.

Data is replicated to micro_db via Kafka topics.

Cleanup

Stop and remove containers:

docker rm -f zookeeper kafka connect
docker stop zero-downtime-migration-* legacy_db micro_db

Remove network:

docker network rm zdm-net
Notes

Ensure all containers are in the same Docker network (zdm-net) for proper communication.

Always check container logs for errors:

docker logs <container_name>

Adjust Kafka advertised listeners if accessing from outside Docker host.

References

Kafka Documentation

Debezium Documentation

Zookeeper Documentation