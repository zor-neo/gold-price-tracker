CREATE DATABASE IF NOT EXISTS gold_tracker_db;
USE gold_tracker_db;

CREATE TABLE IF NOT EXISTS gold_holdings (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    weight_grams DECIMAL(18, 4) NOT NULL,
    weight_tikal DECIMAL(18, 4) NOT NULL,
    purchase_price_total DECIMAL(18, 2) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (weight_grams > 0),
    CHECK (weight_tikal > 0),
    CHECK (purchase_price_total > 0)
);
