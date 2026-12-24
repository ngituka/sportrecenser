-- Active l'extension PostGIS (souvent déjà active avec l'image Docker)
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS equipements (
    id SERIAL PRIMARY KEY,
    data_es_id VARCHAR(50) UNIQUE,          -- Permet de mettre à jour sans créer de doublons
    nom VARCHAR(255) NOT NULL,
    type_sport VARCHAR(150) NOT NULL,
    adresse VARCHAR(255),
    code_postal VARCHAR(10),
    commune VARCHAR(100),
    gratuit BOOLEAN DEFAULT TRUE,
    statut VARCHAR(30) DEFAULT 'OUVERT',    -- OUVERT, FERME_TEMPORAIRE, FERME_DEFINITIF
    location GEOGRAPHY(POINT, 4326) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index géographique indispensable pour la rapidité des requêtes "dans un rayon de X km"
CREATE INDEX IF NOT EXISTS idx_equipements_location 
ON equipements USING GIST (location);

-- Index sur le type de sport et la gratuité pour les filtres
CREATE INDEX IF NOT EXISTS idx_equipements_type_sport ON equipements (type_sport);
CREATE INDEX IF NOT EXISTS idx_equipements_gratuit ON equipements (gratuit);