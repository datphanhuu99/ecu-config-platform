from sqlalchemy.orm import selectinload

from app.models.rx_command import RxCommand, RxPayload, RxPayloadOption
from app.repositories.base_cmd_repo import BaseCmdRepo


class RxCmdRepo(BaseCmdRepo[RxCommand]):
    model = RxCommand

    @classmethod
    def _full_load_options(cls):
        return (
            selectinload(RxCommand.payloads)
            .selectinload(RxPayload.options)
            .selectinload(RxPayloadOption.bits),
        )
