accounts = {}
projects = {}
api_keys = {}


def create_account(account_id: str, name: str):
    accounts[account_id] = {
        "account_id": account_id,
        "name": name,
    }

    return accounts[account_id]


def get_account(account_id: str):
    return accounts.get(account_id)


def create_project(project_id: str, account_id: str, name: str):
    if account_id not in accounts:
        return None

    projects[project_id] = {
        "project_id": project_id,
        "account_id": account_id,
        "name": name,
    }

    return projects[project_id]


def get_project(project_id: str):
    return projects.get(project_id)


def create_api_key(key_id: str, project_id: str, api_key: str):
    project = projects.get(project_id)

    if not project:
        return None

    api_keys[key_id] = {
        "key_id": key_id,
        "project_id": project_id,
        "account_id": project["account_id"],
        "api_key": api_key,
    }

    return api_keys[key_id]


def get_api_key(key_id: str):
    return api_keys.get(key_id)