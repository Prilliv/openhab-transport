#!/usr/bin/env python3
import paho.mqtt.client as mqtt
import time
import random
from datetime import datetime

BROKER = "localhost"
PORT = 1883
TOPIC_PREFIX = "transport"

ROUTE = [
    (50.4501, 30.5234),
    (50.4480, 30.5220),
    (50.4460, 30.5210),
    (50.4450, 30.5200),
    (50.4430, 30.5190),
    (50.4410, 30.5180),
    (50.4390, 30.5170),
    (50.4501, 30.5234),
]

class Bus:
    def __init__(self, id, start_pos=0):
        self.id = id
        self.pos = float(start_pos)
        self.speed = random.uniform(35, 55)
        self.door = "CLOSED"
        self.online = True

    def update(self):
        # Завжди рухаємося
        self.pos = (self.pos + self.speed / 180) % len(ROUTE)

        # Двері
        if random.random() < 0.08:
            self.door = "OPEN" if self.door == "CLOSED" else "CLOSED"

        # Онлайн (іноді коротко пропадає, але повертається)
        if random.random() < 0.03:
            self.online = not self.online

    def get_location(self):
        idx = int(self.pos) % len(ROUTE)
        frac = self.pos - int(self.pos)
        p1 = ROUTE[idx]
        p2 = ROUTE[(idx + 1) % len(ROUTE)]
        lat = p1[0] + (p2[0] - p1[0]) * frac
        lon = p1[1] + (p2[1] - p1[1]) * frac
        return f"{lat:.6f},{lon:.6f}"

client = mqtt.Client()
client.connect(BROKER, PORT, 60)
client.loop_start()

buses = [Bus(1, 0), Bus(2, 2.5), Bus(3, 5)]

print("Емулятор запущено. Ctrl+C для зупинки.")

try:
    while True:
        for bus in buses:
            bus.update()
            client.publish(f"{TOPIC_PREFIX}/bus{bus.id}/location", bus.get_location())
            client.publish(f"{TOPIC_PREFIX}/bus{bus.id}/speed", f"{bus.speed:.1f}")
            client.publish(f"{TOPIC_PREFIX}/bus{bus.id}/door", bus.door)
            client.publish(f"{TOPIC_PREFIX}/bus{bus.id}/online", "ON" if bus.online else "OFF")

        print(f"[{datetime.now().strftime('%H:%M:%S')}] Оновлено")
        time.sleep(4)
except KeyboardInterrupt:
    print("Зупинено.")
finally:
    client.loop_stop()
    client.disconnect()