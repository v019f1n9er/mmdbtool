# ===============================
# импорт библиотек
# ===============================

import csv
import yaml
from netaddr import IPRange, IPSet
from mmdb_writer import MMDBWriter
import logging
from logging.handlers import RotatingFileHandler
import time


# ===============================
# настройки
# ===============================

SOURCE = 'city.csv'                 # путь к исходному CSV файлу
OUTPUT = 'output.mmdb'              # путь к выходному MMDB файлу
MAPPING_FILE = 'mapping.yaml'       # путь к файлу сопоставления полей

DELIMITER =","                      # разделитель в CSV файле
ENCODING = 'utf-8'                  # кодировка CSV файла

LOG_FILE = 'mmdbtool.log'           # путь к файлу логов
LOG_LEVEL = logging.INFO            # уровень логирования
LOG_MAX_SIZE = 10 * 1024 * 1024     # максимальный размер файла логов (5 MB)
LOG_BACKUP_COUNT = 5                # количество резервных копий логов

PROGRESS_INTERVAL = 5.0             # интервал для вывода прогресса в консоль


# ===============================
# настройка логирования
# ===============================

logger = logging.getLogger('mmdbtool')
logger.setLevel(LOG_LEVEL)
logger.propagate = False

formatter = logging.Formatter(
    '%(asctime)s | %(levelname)-8s | %(message)s',
    datefmt='%d-%m-%Y %H:%M:%S'
)

# ------------------------------
# вывод в терминал
# ------------------------------

console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)

# ------------------------------
# вывод в файл с ротацией
# ------------------------------

file_handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=LOG_MAX_SIZE,
    backupCount=LOG_BACKUP_COUNT,
    encoding=ENCODING
)
file_handler.setFormatter(formatter)

# ------------------------------
# добавление обработчиков к логгеру
# ------------------------------

logger.addHandler(console_handler)
logger.addHandler(file_handler)


# ==============================
# использование внешнего файла сопоставления полей
# ==============================

logger.info(
    'MAPPING_LOAD    | file=%s',
    MAPPING_FILE
)

with open(MAPPING_FILE, 'r', encoding=ENCODING) as mapping_file:
    MAPPING = yaml.safe_load(mapping_file)

logger.info(
    'MAPPING_LOADED  | fields=%d',
    len(MAPPING)
)


# ==============================
# определение типов данных
# ==============================

DATA_TYPES = {
    'int': int,
    'float': float,
    'str': str,
}


# ===============================
# инициализация MMDB
# ===============================

writer = MMDBWriter(
    ip_version=6,                   # версия IP (4 или 6)
    ipv4_compatible=True,           # поддержка IPv4-совместимых адресов
    database_type='Custom-Raw',     # тип базы данных
    languages=['en'],               # языки, поддерживаемые базой данных
    description={
        'en': 'Custom GeoIP2 City Database'  # описание базы данных
    }
)


# ===============================
# чтение и парсинг
# ===============================

logger.info(
    'BUILD_STARTED   | source=%s | output=%s',
    SOURCE,
    OUTPUT
)

started = time.perf_counter()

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

            # получаем тип данных для поля
            field_type = DATA_TYPES[rule["type"]]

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

logger.info('WRITE_STARTED   | output=%s', OUTPUT)

writer.to_db_file(OUTPUT)

elapsed = time.perf_counter() - started

logger.info(
    'BUILD_COMPLETED | output=%s | elapsed=%.2fs',
    OUTPUT,
    elapsed
)

logger.info('WRITE_COMPLETED | output=%s', OUTPUT)