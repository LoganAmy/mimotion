import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

from util.aes_help import decrypt_data, encrypt_data


# 北京时间（当天已过分钟数）和当天目标的完成比例。
STEP_SLOTS = ((520, 40), (580, 55), (640, 70), (760, 85), (880, 100))


class StepProgress:
    def __init__(self, step_date, key=None):
        self.date = step_date
        self._key = key
        self._path = Path("encrypted_step_progress.data" if key else ".step_progress.json")
        self._lock = Lock()
        self._account_locks = {}
        try:
            data = self._path.read_bytes()
        except FileNotFoundError:
            self._accounts = {}
        else:
            if key:
                data = decrypt_data(data, key)
            saved = json.loads(data)
            self._accounts = saved["accounts"] if saved["date"] == step_date else {}

    def account_lock(self, user):
        with self._lock:
            if user not in self._account_locks:
                self._account_locks[user] = Lock()
            return self._account_locks[user]

    def get(self, user):
        with self._lock:
            return self._accounts.get(user)

    def record_success(self, user, slot, steps, target):
        with self._lock:
            accounts = {**self._accounts, user: {"slot": slot, "steps": steps, "target": target}}
            data = json.dumps({"date": self.date, "accounts": accounts}).encode("utf-8")
            if self._key:
                data = encrypt_data(data, self._key)
            temporary = NamedTemporaryFile(dir=self._path.parent, delete=False)
            temporary_path = Path(temporary.name)
            try:
                with temporary:
                    temporary.write(data)
                os.replace(temporary_path, self._path)
            finally:
                temporary_path.unlink(missing_ok=True)
            self._accounts = accounts
