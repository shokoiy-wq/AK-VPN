import mysql.connector

from config import *

def get_sale_info(sale_id):
    conn = mysql.connector.connection.MySQLConnection(**db_config)
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM SALE WHERE ID=%s;", (sale_id,))
    info = cur.fetchone()
    cur.close()
    conn.close()
    return info

if __name__ == "__main__":
    pass
