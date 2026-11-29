CREATE DATABASE IF NOT EXISTS smart_waste;
USE smart_waste;

CREATE TABLE IF NOT EXISTS containers (
    id VARCHAR(36) PRIMARY KEY,
    district VARCHAR(100) NOT NULL,
    latitude DOUBLE NOT NULL,
    longitude DOUBLE NOT NULL,
    max_capacity_kg FLOAT NOT NULL,
    priority_level INT DEFAULT 1 -- 1: normal, 3: zone très fréquentée
);

CREATE TABLE IF NOT EXISTS measurements (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    container_id VARCHAR(36) NOT NULL,
    weight_kg FLOAT NOT NULL,
    fill_percentage FLOAT NOT NULL,
    measured_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (container_id) REFERENCES containers(id)
);
