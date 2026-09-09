clients = {}


def create_client(client_id: str, api_key: str, plan: str = "free"):
    clients[client_id] = {
        "api_key": api_key,
        "plan": plan,
    }

    return clients[client_id]


def get_client(client_id: str):
    return clients.get(client_id)

def get_client_by_api_key(api_key: str):
    for client in clients.values():
        if client["api_key"] == api_key:
            return client

    return None


create_client("dev-client", "anubhav-dev-key-2026", "free")

