import csv
import psycopg2
from psycopg2.extras import execute_values
import os
from dotenv import load_dotenv
from pathlib import Path

env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

DB_CONFIG = {
    "dbname": os.getenv("POSTGRES_DB"),
    "user": os.getenv("POSTGRES_USER"),
    "password": os.getenv("POSTGRES_PASSWORD"),
    "host": os.getenv("POSTGRES_HOST", "127.0.0.1"),
    "port": os.getenv("POSTGRES_PORT", 5432),
}

CSV_PATH = "data/data_es.csv"
DEPARTEMENT_TEST = "89"  # Yonne (Auxerre) - passe à None pour toute la France

def clean_bool(val):
    if not val:
        return True
    return str(val).strip().lower() in ("true", "1", "oui", "gratuit")

def import_csv():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    rows_to_insert = []

    with open(CSV_PATH, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, delimiter=";")

        for row in reader:
            # Filtre optionnel sur le département pour le test rapide
            cp = (row.get("inst_cp") or row.get("Code postal") or "").strip()
            if DEPARTEMENT_TEST and not cp.startswith(DEPARTEMENT_TEST):
                continue

            # Récupération des coordonnées GPS
            lat = row.get("equip_y") or row.get("Latitude")
            lng = row.get("equip_x") or row.get("Longitude")
            if not lat or not lng:
                continue

            try:
                lat = float(lat.replace(",", "."))
                lng = float(lng.replace(",", "."))
            except ValueError:
                continue

            data_es_id = (row.get("equip_numero") or "").strip() or None
            nom = (row.get("equip_nom") or row.get("inst_nom") or "Équipement sans nom").strip()
            type_sport = (row.get("equip_type_name") or row.get("equip_type_famille") or "Autre").strip()
            adresse = (row.get("inst_adresse") or "").strip()
            commune = (row.get("new_name") or row.get("com_lib") or "").strip()
            gratuit = clean_bool(row.get("equip_acces_libre"))

            # Attention : dans PostGIS ST_MakePoint prend (longitude, latitude)
            rows_to_insert.append((
                data_es_id, nom[:255], type_sport[:150], adresse[:255], cp[:10], commune[:100], gratuit, lng, lat
            ))

    print(f"{len(rows_to_insert)} équipements trouvés. Insertion en cours...")

    query = """
        INSERT INTO equipements (data_es_id, nom, type_sport, adresse, code_postal, commune, gratuit, location)
        VALUES %s
        ON CONFLICT (data_es_id) DO NOTHING
    """
    template = "(%s, %s, %s, %s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography)"

    execute_values(cur, query, rows_to_insert, template=template, page_size=500)
    conn.commit()
    cur.close()
    conn.close()
    print("Import terminé !")

if __name__ == "__main__":
    import_csv()