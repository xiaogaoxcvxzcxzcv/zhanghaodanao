from pathlib import Path

import db as db_module
import db.global_db as global_db_module


def test_init_recovers_orphan_account_directory(tmp_path: Path, monkeypatch):
    data_dir = tmp_path / "data"
    account_id = "b5a35d78-8728-47cd-9d6d-bd6da08530e2"
    account_dir = data_dir / "accounts" / account_id
    account_dir.mkdir(parents=True)
    brain_path = account_dir / "brain.db"
    brain_path.write_bytes(b"")

    monkeypatch.setattr(db_module, "DATA_DIR", data_dir)
    monkeypatch.setattr(global_db_module, "GLOBAL_DB_PATH", data_dir / "global.db")

    manager = db_module.DBManager()
    try:
        manager.init()
        account = manager.global_db.get_account(account_id)
        accounts = manager.global_db.list_accounts()
    finally:
        manager.close()

    assert account is not None
    assert account["id"] == account_id
    assert account["name"].startswith("历史账号")
    assert account["db_path"] == str(brain_path)
    assert any(item["id"] == account_id for item in accounts)
