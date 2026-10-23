from sqlalchemy.orm import selectinload

from app.models.tx_command import TxCommand, TxPayload
from app.repositories.base_cmd_repo import BaseCmdRepo


class TxCmdRepo(BaseCmdRepo[TxCommand]):
    model = TxCommand

    @classmethod
    def _full_load_options(cls):
        return (selectinload(TxCommand.payloads).selectinload(TxPayload.options),)
