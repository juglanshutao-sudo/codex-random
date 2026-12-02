class VaultError(Exception):
    code = 'invalid'
    exit_code = 2


class IntegrityError(VaultError):
    code = 'integrity'
    exit_code = 3


class BusyError(VaultError):
    code = 'busy'
    exit_code = 5


class ChangedError(VaultError):
    code = 'source_changed'
    exit_code = 6
