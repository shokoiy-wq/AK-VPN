import mysql.connector

from config import *

def insert_customer_data(CID, FIRST_NAME, LAST_NAME=None, USERNAME=None):
    conn = mysql.connector.connection.MySQLConnection(**db_config)
    cur = conn.cursor()
    # if the customer exists already, only update the name and username
    cur.execute("""INSERT INTO CUSTOMER (CID, FIRST_NAME, LAST_NAME, USERNAME) VALUES (%s, %s, %s, %s)
                   ON DUPLICATE KEY UPDATE FIRST_NAME=VALUES(FIRST_NAME), LAST_NAME=VALUES(LAST_NAME), USERNAME=VALUES(USERNAME);""",
                (CID, FIRST_NAME, LAST_NAME, USERNAME))
    conn.commit()
    cur.close()
    conn.close()
    return True

def insert_sale_info(CUSTOMER_CID, MONTHS, VOLUME_GB, PRICE):
    conn = mysql.connector.connection.MySQLConnection(**db_config)
    cur = conn.cursor()
    cur.execute("INSERT INTO SALE (CUSTOMER_CID, MONTHS, VOLUME_GB, PRICE) VALUES (%s, %s, %s, %s);", (CUSTOMER_CID, MONTHS, VOLUME_GB, PRICE))
    conn.commit()
    sale_id = cur.lastrowid
    cur.close()
    conn.close()
    return sale_id

def update_sale_status(SALE_ID, NEW_STATUS, OLD_STATUS):
    conn = mysql.connector.connection.MySQLConnection(**db_config)
    cur = conn.cursor()
    # only changes the row if its status is still OLD_STATUS
    cur.execute("UPDATE SALE SET STATUS=%s WHERE ID=%s AND STATUS=%s;", (NEW_STATUS, SALE_ID, OLD_STATUS))
    conn.commit()
    changed = cur.rowcount > 0
    cur.close()
    conn.close()
    return changed

if __name__ == "__main__":
    pass
