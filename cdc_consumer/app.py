from confluent_kafka import Consumer
import json

c = Consumer({
    'bootstrap.servers': 'kafka:9092',
    'group.id': 'cdc_group',
    'auto.offset.reset': 'earliest'
})

c.subscribe(['cdc.legacy.orders'])

while True:
    msg = c.poll(1.0)
    if msg is None:
        continue
    if msg.error():
        print("Consumer error:", msg.error())
        continue

    event = json.loads(msg.value().decode('utf-8'))
    with open('output/cdc_events.jsonl', 'a') as f:
        f.write(json.dumps(event) + "\n")