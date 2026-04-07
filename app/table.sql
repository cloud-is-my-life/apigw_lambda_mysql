CREATE DATABASE IF NOT EXISTS skills;
USE skills;

CREATE TABLE IF NOT EXISTS products (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(255) NOT NULL,
    price      DECIMAL(10, 2) NOT NULL,
    stock      INT NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO products (name, price, stock) VALUES
    ('MacBook Pro 14', 2490000.00, 10),
    ('LG 그램 16',     1590000.00, 15),
    ('iPad Air',        899000.00, 30),
    ('기계식 키보드',    129000.00, 50),
    ('USB-C 허브',       45000.00, 100);
