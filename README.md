# Диспетчерська громадського транспорту  
openHAB 4.x + Mosquitto (Docker)

Панель диспетчера маршруту: автобуси на карті, табло зупинок, контроль інтервалу та втрати зв’язку.

## Архітектура

```mermaid
flowchart LR
    subgraph Emulator["Емулятор (Python)"]
        E[bus_emulator.py]
    end

    subgraph MQTT["Mosquitto"]
        M[(MQTT Broker<br/>порт 1883)]
    end

    subgraph OH["openHAB 4.3"]
        T[Things<br/>MQTT]
        I[Items<br/>Location / Number / String / Switch]
        R[Rules<br/>DSL]
        P[Persistence<br/>RRD4j]
        UI[MainUI<br/>Карта + Маршрут]
    end

    E -->|publish<br/>transport/busN/*| M
    M -->|subscribe| T
    T --> I
    I --> R
    I --> P
    I --> UI
    R -->|алерти| I
```

## Семантична модель

| Рівень          | Елементи                                      | Приклади Items                          |
|-----------------|-----------------------------------------------|-----------------------------------------|
| **Location**    | Місця на маршруті                             | `Stop1_Location`, `Stop2_Location`      |
| **Equipment**   | Автобуси як обладнання                        | Група `gBuses`, окремі автобуси         |
| **Point**       | Вимірювані/керовані точки                     | `Bus1_Location`, `Bus1_Speed`, `Bus1_Door`, `Bus1_Online`, `Stop1_Board`, `Interval_Alert` |

- **Location** — фіксовані точки зупинок (координати).
- **Equipment** — логічні сутності «Автобус 1/2/3».
- **Point** — дані, які надходять з MQTT і відображаються в UI (позиція, швидкість, двері, онлайн, табло, алерти).

## Правила (тригер → умова → дія)

### 1. Алерт інтервалу між автобусами
- **Тригер**: Cron `0 */1 * * * ?` (кожну хвилину)
- **Умова**: Час з моменту останнього «проходження» > 15 хв
- **Дія**: `Interval_Alert` → ON, запис у `Alert_Log`

### 2. Алерт втрати зв’язку
- **Тригер**: Зміна стану `BusN_Online` на `OFF`
- **Умова**: —
- **Дія**: Запис у `Alert_Log` («автобус offline»)

### 3. Логування оновлень (допоміжне)
- **Тригер**: Зміна `BusN_Speed` або `BusN_Location`
- **Умова**: —
- **Дія**: Лог у openHAB (для діагностики)

## Структура репозиторію

```
openhab-transport/
├── docker-compose.yml
├── mosquitto/config/mosquitto.conf
├── conf/
│   ├── things/transport.things
│   ├── items/transport.items
│   ├── rules/dispatcher.rules
│   └── persistence/rrd4j.persist
├── emulator/
│   ├── bus_emulator.py
│   └── requirements.txt
├── pages/                  # приклади YAML (карта / маршрут)
└── README.md
```

## Запуск

1. Розпакувати та перейти в каталог:
   ```bash
   cd openhab-transport
   mkdir -p userdata addons mosquitto/data mosquitto/log
   ```

2. Запустити контейнери:
   ```bash
   docker compose up -d
   ```

3. Відкрити http://localhost:8080  
   Встановити аддони:
   - MQTT Binding
   - RRD4j Persistence  
   Потім: `docker compose restart openhab`

4. Things створюються з `conf/things/`.  
   Items можна завантажити з файлу або створити вручну через UI і прив’язати до каналів MQTT.

5. Сторінки MainUI:
   - **Карта** — Create map view, додати маркери на `Bus1_Location`, `Bus2_Location`, `Bus3_Location`.  
     Tile Layer: `https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png`
   - **Маршрут** — Create layout, Label Cell з Footer `=items.BusN_Speed.displayState` тощо.

6. Запустити емулятор:
   ```bash
   cd emulator
   pip install -r requirements.txt
   python bus_emulator.py
   ```

## Емулятор

`emulator/bus_emulator.py` симулює 3 автобуси:
- рух по фіксованому маршруту (координати приблизно Київ);
- публікація кожні ~4 с: позиція, швидкість, двері, онлайн;
- топіки: `transport/bus{1,2,3}/location|speed|door|online`.

## Persistence

RRD4j зберігає швидкості (`Bus1_Speed` та ін.) зі стратегіями `everyChange` + `everyMinute`.  
Графік можна додати на сторінку «Маршрут» через Chart widget.

## Примітки

- Для продакшену замініть емулятор на реальні MQTT-джерела.
- Алерти пишуться в `Alert_Log`.
- Координати маршруту — демонстраційні.
