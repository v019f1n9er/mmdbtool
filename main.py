# ===============================
# импорт библиотек
# ===============================

import csv
from netaddr import IPRange, IPSet
from mmdb_writer import MMDBWriter


# ===============================
# настройки
# ===============================

SOURCE = 'v1/city.csv'  # путь к исходному CSV файлу
OUTPUT = 'v1/output.mmdb'  # путь к выходному MMDB файлу

DELIMITER =","  # разделитель в CSV файле
ENCODING = 'utf-8'  # кодировка CSV файла


# ==============================
# сопоставление полей CSV с полями MMDB
# ==============================

MAPPING = {
    "continent.code": {
        "index": 2,
        "type": str,
    },
    "country.iso_code": {
        "index": 3,
        "type": str
    },
    "subdivision.names.en": {
        "index": 4,
        "type": str
    },
    "city.names.en": {
        "index": 5,
        "type": str
    },
    "location.latitude": {
        "index": 6,
        "type": float
    },
    "location.longitude": {
        "index": 7,
        "type": float
    }
}


# ===============================
# инициализация MMDB
# ===============================

writer = MMDBWriter(
    ip_version=6,  # версия IP (4 или 6)
    ipv4_compatible=True,  # поддержка IPv4-совместимых адресов
    database_type='Custom-Raw',  # тип базы данных
    languages=['en'],  # языки, поддерживаемые базой данных
    description={
        'en': 'Custom GeoIP2 City Database'  # описание базы данных
    }
)


# ===============================
# чтение и парсинг
# ===============================

with open(SOURCE, 'r', encoding=ENCODING) as source:
    reader = csv.reader(source, delimiter=DELIMITER)

    # ------------------------------
    # разделение ip-адресов и данных
    # ------------------------------
    for row in reader:

        # ------------------------------
        # извлечение границ IP-диапазона
        # ------------------------------

        start_ip = row[0]
        end_ip = row[1]

        # ------------------------------
        # формирование записи MMDB
        # ------------------------------

        data = {}

        for field, rule in MAPPING.items():

            # получаем индекс столбца CSV
            index = rule["index"]
            field_type = rule["type"]

            # извлекаем исходное значение
            value = row[index]
            value = field_type(value)

            # ------------------------------
            # построение вложенного словаря
            # ------------------------------

            # разделяем путь на отдельные ключи
            parts = field.split(".")

            # начинаем с корневого словаря
            current = data

            # создаём промежуточные словари и переходим на следующий уровень
            for part in parts[:-1]:
                current = current.setdefault(part, {})

            # записываем значение в конечное поле
            current[parts[-1]] = value

        # ------------------------------
        # преобразование IP-диапазона
        # ------------------------------

        ip_range = IPRange(start_ip, end_ip)
        networks = IPSet(ip_range)

        # ------------------------------
        # добавление записи в MMDB
        # ------------------------------

        writer.insert_network(networks, data)


# ============================================================
# Сохранение MMDB
# ============================================================

writer.to_db_file(OUTPUT)

print(f"MMDB файл успешно создан: {OUTPUT}")