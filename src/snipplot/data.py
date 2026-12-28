"""Turn any table (list of dicts, dict of columns, pandas, polars) into columns."""

import math
from datetime import date, datetime


def to_columns(data):
    if hasattr(data, "to_dict"):
        try:
            data = data.to_dict("list")  # pandas
        except TypeError:
            data = data.to_dict(as_series=False)  # polars
    if isinstance(data, dict):
        columns = {str(k): list(v) for k, v in data.items()}
        if len({len(v) for v in columns.values()}) > 1:
            raise ValueError("All columns must have the same length.")
    else:
        rows = list(data)
        names = list(dict.fromkeys(k for row in rows for k in row))
        columns = {str(n): [row.get(n) for row in rows] for n in names}
    if not columns or not next(iter(columns.values())):
        raise ValueError("The data is empty.")
    return columns


def column(columns, name):
    if name not in columns:
        raise KeyError(f"No column {name!r}. The data has: {', '.join(columns)}.")
    return columns[name]


def number(value, name=""):
    """A float, or None when the value is missing."""
    if value is None or value == "":
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Column {name!r} has a value that is not a number: {value!r}.") from None
    return value if math.isfinite(value) else None


def numbers(columns, name):
    return [number(v, name) for v in column(columns, name)]


def positions(columns, name):
    """Numbers or dates for the x axis. Returns (values, are_dates)."""
    values = column(columns, name)
    dates = [v for v in values if isinstance(v, date)]
    if not dates:
        return [number(v, name) for v in values], False
    out = []
    for v in values:
        if v is None or v != v:  # None or NaT
            out.append(None)
        elif isinstance(v, date):
            seconds = v.hour * 3600 + v.minute * 60 + v.second if isinstance(v, datetime) else 0
            out.append(v.toordinal() + seconds / 86400)
        else:
            raise ValueError(f"Column {name!r} mixes dates and other values: {v!r}.")
    return out, True


def names_list(value):
    return [value] if isinstance(value, str) else list(value)


def nice_ticks(low, high, count=5):
    if high == low:
        return [low]
    raw = (high - low) / max(count, 1)
    power = 10 ** math.floor(math.log10(raw))
    step = next(m * power for m in (1, 2, 2.5, 5, 10) if m * power >= raw * 0.999)
    first = math.ceil(low / step - 1e-9)
    last = math.floor(high / step + 1e-9)
    return [round(i * step, 10) for i in range(first, last + 1)]


def format_number(value):
    size = abs(value)
    for limit, suffix in ((1e9, "B"), (1e6, "M"), (1e4, "k")):
        if size >= limit:
            divisor = 1e3 if suffix == "k" else limit
            return f"{value / divisor:.1f}".rstrip("0").rstrip(".") + suffix
    if size >= 1000:
        return f"{value:,.0f}"
    return f"{value:.2f}".rstrip("0").rstrip(".") if value % 1 else f"{value:.0f}"
