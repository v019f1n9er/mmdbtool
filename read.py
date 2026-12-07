import maxminddb

with maxminddb.open_database("output_1.mmdb") as db:
    metadata = db.metadata()
    
    print(f"версия IP: {metadata.ip_version}")
    print(f"тип базы данных: {metadata.database_type}")

    print(f"IPv4:")  # пример запроса для IPv4
    print(db.get("192.0.2.4"))

    print(f"IPv6:")  # пример запроса для IPv6
    print(db.get("2001:db8::42"))