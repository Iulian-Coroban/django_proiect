CREATE USER iulian_db WITH PASSWORD 'INLOCUIESTE_CU_PAROLA_TA';

ALTER ROLE iulian_db SET client_encoding TO 'utf8';
ALTER ROLE iulian_db SET default_transaction_isolation TO 'read committed';
ALTER ROLE iulian_db SET timezone TO 'UTC';

CREATE DATABASE magazin_db OWNER iulian_db;

GRANT ALL PRIVILEGES ON DATABASE magazin_db TO iulian_db;
GRANT ALL ON SCHEMA public TO iulian_db;
