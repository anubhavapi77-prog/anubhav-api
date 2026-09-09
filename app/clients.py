clients = {}


def create_client(client_id: str, api_key: str, plan: str = "free"):
    clients[client_id] = {
        "api_key": api_key,
        "plan": plan,
        "activation_bonus_granted": False,
    }

    return clients[client_id]


def get_client(client_id: str):
    return clients.get(client_id)


def get_client_by_api_key(api_key: str):
    for client in clients.values():
        if client["api_key"] == api_key:
            return client

    return None


def grant_activation_bonus(client_id: str) -> bool:
    client = get_client(client_id)

    if not client:
        return False

    if client["activation_bonus_granted"]:
        return False

    if client["plan"] == "free":
        return False

    client["activation_bonus_granted"] = True

    return True


create_client("dev-client", "anubhav-dev-key-2026", "free")