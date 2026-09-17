import os
import pg8000
from dotenv import load_dotenv


load_dotenv()


def get_connection():
    database_url = os.environ["DATABASE_URL"]

    prefix = "postgresql://"
    if database_url.startswith(prefix):
        database_url = database_url[len(prefix):]

    user_and_host, database = database_url.split("/", 1)
    user_password, host_port = user_and_host.split("@", 1)
    user, password = user_password.split(":", 1)
    host, port = host_port.split(":", 1)

    return pg8000.dbapi.connect(
        user=user,
        password=password,
        host=host,
        port=int(port),
        database=database,
    )