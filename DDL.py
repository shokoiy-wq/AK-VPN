import mysql.connector

from config import *

def drop_n_create_database(db_name):
    conn = mysql.connector.connection.MySQLConnection(user=db_config['user'], password=db_config['password'], host=db_config['host'])
    cur = conn.cursor()
    cur.execute(f"DROP DATABASE IF EXISTS {db_name};")
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {db_name} CHARACTER SET utf8mb4;")
    cur.close()
    conn.close()
    print(f'database {db_name} created')


def create_table_customer():
    conn = mysql.connector.connection.MySQLConnection(**db_config)
    cur = conn.cursor()
    cur.execute("""
                CREATE TABLE IF NOT EXISTS CUSTOMER (
                    `CID`                   BIGINT UNSIGNED NOT NULL PRIMARY KEY,
                    `FIRST_NAME`            VARCHAR(200) NOT NULL,
                    `LAST_NAME`             VARCHAR(100),
                    `USERNAME`              VARCHAR(100),
                    `REGISTER_DATE`         DATETIME DEFAULT CURRENT_TIMESTAMP,
                    `LAST_UPDATE`           DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                );
                """)
    cur.close()
    conn.close()
    print(f'table customer created successfully')


def create_table_sale():
    conn = mysql.connector.connection.MySQLConnection(**db_config)
    cur = conn.cursor()
    cur.execute("""
                CREATE TABLE IF NOT EXISTS SALE (
                    `ID`                    INT UNSIGNED NOT NULL PRIMARY KEY AUTO_INCREMENT,
                    `CUSTOMER_CID`          BIGINT UNSIGNED NOT NULL,
                    `MONTHS`                TINYINT UNSIGNED NOT NULL,
                    `VOLUME_GB`             SMALLINT UNSIGNED NOT NULL,
                    `PRICE`                 INT UNSIGNED NOT NULL,
                    `STATUS`                VARCHAR(20) NOT NULL DEFAULT 'pending',
                    `REGISTER_DATE`         DATETIME DEFAULT CURRENT_TIMESTAMP,
                    `LAST_UPDATE`           DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (CUSTOMER_CID) REFERENCES CUSTOMER(CID)
                );
                """)
    cur.close()
    conn.close()
    print(f'table sale created successfully')

if __name__ == "__main__":
    drop_n_create_database(db_config['database'])
    create_table_customer()
    create_table_sale()

    
