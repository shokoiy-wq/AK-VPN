import os
from dotenv import load_dotenv

load_dotenv()

db_config = {
    'user'      :   os.environ.get('database_user'),
    'password'  :   os.environ.get('database_password'),
    'host'      :   os.environ.get('database_host', 'localhost'),
    'database'  :   os.environ.get('database_name'),
    'charset'   :   'utf8mb4',
}
