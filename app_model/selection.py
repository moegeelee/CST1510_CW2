"""Country filter totals."""


class CountrySelection:
    """Track how many country records match the filters."""

    def __init__(self, shown, total):
        self.shown = shown
        self.total = total

    def summary(self):
        return f"Showing {self.shown} of {self.total} entries"

    def percent(self):
        """Return the share shown, or None when there is no data."""
        if self.total == 0:
            return None
        return 100 * self.shown / self.total
