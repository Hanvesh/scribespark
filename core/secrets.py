class SecretStore:
    """Credential storage backed by the desktop OS keyring; no plaintext fallback."""
    SERVICE = "scribespark"

    def __init__(self):
        try:
            import keyring
            self._keyring = keyring
        except ImportError:
            self._keyring = None

    @property
    def available(self):
        return self._keyring is not None

    def set(self, key, value):
        if not self._keyring:
            raise RuntimeError("Python keyring is unavailable. Install requirements and enable GNOME Keyring.")
        self._keyring.set_password(self.SERVICE, key, value)

    def get(self, key):
        return self._keyring.get_password(self.SERVICE, key) if self._keyring else None

    def delete(self, key):
        if self._keyring:
            try:
                self._keyring.delete_password(self.SERVICE, key)
            except self._keyring.errors.PasswordDeleteError:
                pass
