"""Compare annual World Bank observations for the same range of years."""

import pandas as pd

# Each measure has a column, a unit and a unit for the change.
MEASURES = {
    "Population": ("population", "people", "people"),
    "Internet use": ("internet", "% of population", "percentage points"),
    "Life expectancy at birth": ("life_expectancy", "years", "years"),
}


class CountryComparison:
    def __init__(self, data, countries, measure, start, end):
        if start >= end:
            raise ValueError("Select two different years.")
        if len(countries) != 2 or countries[0] == countries[1]:
            raise ValueError("Select two different countries.")
        self.measure = measure
        column, self.unit, self.change_unit = MEASURES[measure]
        self.start, self.end = start, end
        selected = data[data["country"].isin(countries) & data["year"].between(start, end)]
        self.values = selected.pivot(index="year", columns="country", values=column)
        self.values = self.values.reindex(index=range(start, end + 1), columns=countries)

    def change(self, country):
        """An absent endpoint leaves the change unknown."""
        series = self.values[country]
        if pd.isna(series[self.start]) or pd.isna(series[self.end]):
            return None
        return series[self.end] - series[self.start]

    def display(self, number, signed=False):
        if pd.isna(number):
            return "No data"
        sign = "+" if signed and number > 0 else ""
        if self.measure == "Population":
            return f"{sign}{number:,.0f}"
        return f"{sign}{number:,.2f}"

    def summary(self):
        lines = [f"World Bank, {self.measure} ({self.unit}), {self.start} to {self.end}."]
        for country in self.values:
            yearly = ", ".join(
                f"{year} = {self.display(value)}"
                for year, value in self.values[country].items()
            )
            change = self.display(self.change(country), signed=True)
            lines.append(f"{country}: {yearly}. Change ({self.change_unit}): {change}.")
        return "\n".join(lines)
