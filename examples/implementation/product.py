"""Minimal product helper cited by SYM-02. The digest check uses these bytes."""


class ProductStore:
    def _release(self, item: str) -> None:
        self.stock[item] += 1
