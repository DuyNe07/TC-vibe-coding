"""Links of a task (BR-28)."""

import re

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.so_tasks.constants import LINK_ADDRESS_MAX, LINK_NAME_MAX, LINKS_PER_TASK
from backend.features.so_tasks.models.checks import LinkCheck

WEB_ADDRESS = re.compile(r"https?://\S", re.IGNORECASE)
FOLDER_ADDRESS = re.compile(r"[A-Za-z]:\\|\\\\[^\\\s]")


class LinkRule(BaseBusinessRule[LinkCheck]):
    code = "BR-28"
    message = (
        "Hãy nhập tên (tối đa 100 ký tự) và địa chỉ bắt đầu bằng http://, https://, ổ đĩa (ví dụ D:\\) hoặc \\\\. "
        "Mỗi việc tối đa 20 đường dẫn."
    )
    field = "address"

    def is_satisfied_by(self, target: LinkCheck) -> bool:
        address = target.address
        return (
            1 <= len(target.name) <= LINK_NAME_MAX
            and len(address) <= LINK_ADDRESS_MAX
            and address.isprintable()  # one line: no line break or hidden character
            and bool(WEB_ADDRESS.match(address) or FOLDER_ADDRESS.match(address))
            and target.existing < LINKS_PER_TASK
        )


class LinkBusiness(BaseBusiness[LinkCheck]):
    def rules(self) -> tuple[LinkRule]:
        return (LinkRule(),)

    def is_web(self, address: str) -> bool:
        """BR-28 a web address can be opened from the screen; a folder is only shown to be copied."""
        return bool(WEB_ADDRESS.match(address))
