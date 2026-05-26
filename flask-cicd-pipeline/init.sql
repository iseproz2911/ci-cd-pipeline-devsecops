CREATE DATABASE IF NOT EXISTS webvuldemo;
USE webvuldemo;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50),
    password VARCHAR(255),
    email VARCHAR(100),
    otp_code VARCHAR(10),
    is_admin TINYINT(1),
    avatar VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS otps (
    email VARCHAR(255) PRIMARY KEY,
    otp INT,
    expiry DATETIME
);

INSERT INTO otps (email, otp, expiry) 
VALUES ('usera@example.com', 123456, NOW() + INTERVAL 10 MINUTE)
ON DUPLICATE KEY UPDATE otp=123456;

INSERT INTO users (username, password, email, is_admin) 
VALUES ('alice', 'password123', 'alice@example.com', 0),
       ('bob', 'secret', 'bob@example.com', 1);