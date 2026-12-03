"""Altair charts and pt-BR number formatting for the dashboard."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

import altair as alt

from lumen.dashboard.theme import Theme, altair_config

MONTHS_PT = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

# Vega expressions: compact pt-BR currency axis and month labels with the year on January.
_CURRENCY_AXIS = (
    "datum.value >= 1e6 ? replace(format(datum.value / 1e6, '.1f'), '.', ',') + ' mi'"
    " : datum.value >= 1e3 ? format(datum.value / 1e3, '.0f') + ' mil'"
    " : format(datum.value, '.0f')"
)
_MONTH_AXIS = (
    "["
    + ", ".join(f"'{m}'" for m in MONTHS_PT)
    + "][month(datum.value)] + (month(datum.value) == 0 ? ' ' + year(datum.value) : '')"
)


def brl(value: Decimal | float) -> str:
    """R$ with pt-BR separators: R$ 15.735.527,03."""
    return "R$ " + f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def integer(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def decimal(value: float, places: int = 2) -> str:
    return f"{value:.{places}f}".replace(".", ",")


def percent(value: float, places: int = 1) -> str:
    return f"{value * 100:.{places}f}".replace(".", ",") + "%"


def month_label(month: date) -> str:
    return f"{MONTHS_PT[month.month - 1]}/{month.year}"


def _finish(chart: alt.Chart | alt.LayerChart, theme: Theme) -> alt.Chart | alt.LayerChart:
    config = altair_config(theme)
    finished: alt.Chart | alt.LayerChart = (
        chart.properties(height="container", width="container")
        .configure(background=config["background"], font=config["font"])
        .configure_view(stroke=None)
        .configure_axis(**config["axis"])
        .configure_axisX(**config["axisX"])
        .configure_axisY(**config["axisY"])
    )
    return finished


def monthly_bars(
    months: Sequence[date], values: Sequence[float], tooltips: Sequence[str], theme: Theme
) -> alt.Chart | alt.LayerChart:
    data = {
        "values": [
            {"month": m.isoformat(), "value": v, "label": month_label(m), "tip": tip}
            for m, v, tip in zip(months, values, tooltips, strict=True)
        ]
    }
    chart = (
        alt.Chart(data)
        .mark_bar(color=theme.series, cornerRadiusEnd=4, width={"band": 0.62})
        .encode(
            x=alt.X(
                "month:T",
                timeUnit="yearmonth",
                title=None,
                axis=alt.Axis(
                    labelExpr=_MONTH_AXIS,
                    tickCount={"interval": "month", "step": 3},
                    labelOverlap=True,
                ),
            ),
            y=alt.Y("value:Q", title=None, axis=alt.Axis(labelExpr=_CURRENCY_AXIS)),
            tooltip=[alt.Tooltip("label:N", title="Mês"), alt.Tooltip("tip:N", title="Receita")],
        )
    )
    return _finish(chart, theme)


def monthly_line(
    months: Sequence[date], values: Sequence[int], theme: Theme
) -> alt.Chart | alt.LayerChart:
    data = {
        "values": [
            {"month": m.isoformat(), "value": v, "label": month_label(m), "tip": integer(v)}
            for m, v in zip(months, values, strict=True)
        ]
    }
    base = alt.Chart(data).encode(
        x=alt.X(
            "month:T",
            timeUnit="yearmonth",
            title=None,
            axis=alt.Axis(
                labelExpr=_MONTH_AXIS, tickCount={"interval": "month", "step": 3}, labelOverlap=True
            ),
        ),
        y=alt.Y(
            "value:Q",
            title=None,
            axis=alt.Axis(labelExpr="replace(format(datum.value, ',.0f'), ',', '.')"),
        ),
    )
    area = base.mark_area(
        line=False,
        color={
            "gradient": "linear",
            "stops": [
                {"color": theme.series_soft, "offset": 0},
                {"color": "transparent", "offset": 1},
            ],
            "x1": 1,
            "x2": 1,
            "y1": 0,
            "y2": 1,
        },
    )
    line = base.mark_line(color=theme.series, strokeWidth=2, interpolate="monotone")
    hover = base.mark_point(size=90, opacity=0, filled=True, color=theme.series).encode(
        tooltip=[alt.Tooltip("label:N", title="Mês"), alt.Tooltip("tip:N", title="Pedidos")]
    )
    return _finish(alt.LayerChart(layer=[area, line, hover]), theme)


def ranked_bars(
    names: Sequence[str],
    values: Sequence[float],
    tooltips: Sequence[str],
    theme: Theme,
    *,
    horizontal: bool,
    value_title: str = "Receita",
    axis_expr: str = _CURRENCY_AXIS,
    domain: tuple[float, float] | None = None,
    band_width: float = 0.62,
    value_labels: bool = False,
    intervals: Sequence[tuple[float, float]] | None = None,
) -> alt.Chart | alt.LayerChart:
    data = {
        "values": [
            {"name": n, "value": v, "tip": tip, "low": low, "high": high}
            for n, v, tip, (low, high) in zip(
                names, values, tooltips, intervals or [(v, v) for v in values], strict=True
            )
        ]
    }
    order = list(names)
    category = alt.Axis(labelLimit=150, ticks=False)
    measure = alt.Axis(labelExpr=axis_expr, grid=True)
    scale = alt.Scale(domain=list(domain)) if domain else alt.Scale()
    if horizontal:
        x = alt.X("value:Q", title=None, axis=measure, scale=scale)
        y = alt.Y("name:N", sort=order, title=None, axis=category)
    else:
        x = alt.X("name:N", sort=order, title=None, axis=alt.Axis(labelAngle=0, ticks=False))
        y = alt.Y("value:Q", title=None, axis=measure, scale=scale)
    band = {"band": band_width}
    bars = (
        alt.Chart(data).mark_bar(color=theme.series, cornerRadiusEnd=4, height=band)
        if horizontal
        else alt.Chart(data).mark_bar(color=theme.series, cornerRadiusEnd=4, width=band)
    )
    chart = bars.encode(
        x=x,
        y=y,
        tooltip=[alt.Tooltip("name:N", title=""), alt.Tooltip("tip:N", title=value_title)],
    )
    layers: list[alt.Chart] = [chart]
    if intervals is not None and not horizontal:
        layers.append(
            alt.Chart(data)
            .mark_rule(color=theme.text_muted, strokeWidth=1.5)
            .encode(x=x, y="low:Q", y2="high:Q")
        )
    if value_labels:
        labels = (
            alt.Chart(data)
            .mark_text(
                dx=8 if horizontal else 0,
                dy=0 if horizontal else -14,
                align="left" if horizontal else "center",
                color=theme.text,
                fontSize=12,
                fontWeight=600,
            )
            .encode(x=x, y=y, text="tip:N")
        )
        layers.append(labels)
    if len(layers) > 1:
        return _finish(alt.LayerChart(layer=layers), theme)
    return _finish(chart, theme)
