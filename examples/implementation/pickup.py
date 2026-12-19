"""Minimal pickup helper cited by SYM-04. The digest check uses these bytes."""


class PickupStore:
    def _release(self, sku: str) -> None:
        self.stock[sku] += 1
