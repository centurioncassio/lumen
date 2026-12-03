"""Altair charts and pt-BR number formatting for the dashboard."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Literal

import altair as alt

from lumen.dashboard.theme import MIN_FONT_PX, Theme, altair_config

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


def brl_compact(value: Decimal | float) -> str:
    """Compact pt-BR currency label for direct bar annotations: R$ 1,2 mi / R$ 850 mil."""
    amount = float(value)
    if abs(amount) >= 1_000_000:
        return f"R$ {amount / 1_000_000:.1f}".replace(".", ",") + " mi"
    if abs(amount) >= 1_000:
        return f"R$ {amount / 1_000:.0f} mil"
    return f"R$ {amount:.0f}"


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
    peak = max(values, default=0.0)
    data = {
        "values": [
            {
                "month": m.isoformat(),
                "value": v,
                "label": month_label(m),
                "tip": tip,
                "color": theme.series_highlight if v == peak and peak > 0 else theme.series,
                "opacity": 1.0 if v == peak and peak > 0 else 0.84,
            }
            for m, v, tip in zip(months, values, tooltips, strict=True)
        ]
    }
    bars = (
        alt.Chart(data)
        .mark_bar(cornerRadiusEnd=5, width={"band": 0.64})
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
            color=alt.Color("color:N", scale=None, legend=None),
            opacity=alt.Opacity("opacity:Q", scale=None, legend=None),
            tooltip=[alt.Tooltip("label:N", title="Mês"), alt.Tooltip("tip:N", title="Receita")],
        )
    )
    layers: list[alt.Chart] = [bars]
    if len(values) >= 2:
        mean_val = sum(values) / len(values)
        mean_data = {"values": [{"mean": mean_val, "tip": f"Média mensal: {brl(mean_val)}"}]}
        layers.append(
            alt.Chart(mean_data)
            .mark_rule(color=theme.accent_secondary, strokeDash=[5, 4], strokeWidth=1.8)
            .encode(y="mean:Q", tooltip=[alt.Tooltip("tip:N", title="Referência")])
        )
    if len(layers) > 1:
        return _finish(alt.LayerChart(layer=layers), theme)
    return _finish(bars, theme)


def monthly_line(
    months: Sequence[date], values: Sequence[int], theme: Theme
) -> alt.Chart | alt.LayerChart:
    peak = max(values, default=0)
    data = {
        "values": [
            {
                "month": m.isoformat(),
                "value": v,
                "label": month_label(m),
                "tip": integer(v),
                "is_peak": v == peak and peak > 0,
            }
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
    line = base.mark_line(color=theme.series, strokeWidth=2.5, interpolate="monotone")
    points = base.mark_point(
        filled=True,
        color=theme.series,
        stroke=theme.background,
        strokeWidth=1.2,
    ).encode(
        size=alt.condition("datum.is_peak", alt.value(95), alt.value(34)),
        tooltip=[alt.Tooltip("label:N", title="Mês"), alt.Tooltip("tip:N", title="Pedidos")],
    )
    layers: list[alt.Chart] = [area, line, points]
    if len(values) >= 2:
        mean_val = sum(values) / len(values)
        mean_data = {
            "values": [{"mean": mean_val, "tip": f"Média mensal: {integer(round(mean_val))}"}]
        }
        layers.append(
            alt.Chart(mean_data)
            .mark_rule(color=theme.accent_secondary, strokeDash=[5, 4], strokeWidth=1.8)
            .encode(y="mean:Q", tooltip=[alt.Tooltip("tip:N", title="Referência")])
        )
    return _finish(alt.LayerChart(layer=layers), theme)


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
    band_width: float = 0.64,
    value_labels: bool = False,
    direct_labels: Sequence[str] | None = None,
    intervals: Sequence[tuple[float, float]] | None = None,
    bar_colors: Sequence[str] | None = None,
    highlight_first: bool = False,
    reference_line: float | None = None,
) -> alt.Chart | alt.LayerChart:
    labels_text = direct_labels if direct_labels is not None else tooltips
    colors = (
        list(bar_colors)
        if bar_colors is not None
        else [
            theme.series_highlight if (highlight_first and i == 0) else theme.series
            for i in range(len(names))
        ]
    )
    opacities = [
        1.0 if (bar_colors is not None or not highlight_first or i == 0) else 0.84
        for i in range(len(names))
    ]
    data = {
        "values": [
            {
                "name": n,
                "value": v,
                "tip": tip,
                "label": lbl,
                "low": low,
                "high": high,
                "color": col,
                "opacity": op,
            }
            for n, v, tip, lbl, (low, high), col, op in zip(
                names,
                values,
                tooltips,
                labels_text,
                intervals or [(v, v) for v in values],
                colors,
                opacities,
                strict=True,
            )
        ]
    }
    order = list(names)
    category = alt.Axis(labelLimit=210, ticks=False)
    measure = alt.Axis(labelExpr=axis_expr, grid=True)
    if domain:
        scale = alt.Scale(domain=list(domain))
    elif horizontal and value_labels:
        max_val = max(values, default=0.0)
        scale = alt.Scale(domain=[0, max_val * 1.24]) if max_val > 0 else alt.Scale()
    else:
        scale = alt.Scale()

    if horizontal:
        x = alt.X("value:Q", title=None, axis=measure, scale=scale)
        y = alt.Y("name:N", sort=order, title=None, axis=category)
    else:
        x = alt.X(
            "name:N",
            sort=order,
            title=None,
            axis=alt.Axis(
                labelAngle=-45 if len(names) > 12 else 0,
                ticks=False,
                labelOverlap="greedy" if len(names) > 12 else False,
            ),
        )
        y = alt.Y("value:Q", title=None, axis=measure, scale=scale)

    band = {"band": band_width}
    bars = (
        alt.Chart(data).mark_bar(cornerRadiusEnd=5, height=band)
        if horizontal
        else alt.Chart(data).mark_bar(cornerRadiusEnd=5, width=band)
    )
    chart = bars.encode(
        x=x,
        y=y,
        color=alt.Color("color:N", scale=None, legend=None),
        opacity=alt.Opacity("opacity:Q", scale=None, legend=None),
        tooltip=[alt.Tooltip("name:N", title=""), alt.Tooltip("tip:N", title=value_title)],
    )
    layers: list[alt.Chart] = [chart]
    if reference_line is not None and not horizontal:
        ref_data = {"values": [{"ref": reference_line}]}
        layers.append(
            alt.Chart(ref_data)
            .mark_rule(color=theme.text_muted, strokeDash=[5, 4], strokeWidth=1.5)
            .encode(y=alt.Y("ref:Q", scale=scale))
        )
    if intervals is not None and not horizontal:
        layers.append(
            alt.Chart(data)
            .mark_rule(color=theme.text, strokeWidth=2)
            .encode(x=x, y="low:Q", y2="high:Q")
        )
    if value_labels:
        anchor_y = alt.Y("high:Q", scale=scale) if (intervals and not horizontal) else y
        labels = (
            alt.Chart(data)
            .mark_text(
                dx=8 if horizontal else 0,
                dy=0 if horizontal else -12,
                align="left" if horizontal else "center",
                color=theme.text,
                fontSize=MIN_FONT_PX if horizontal else MIN_FONT_PX + 1,
                fontWeight=700,
            )
            .encode(x=x, y=anchor_y, text="label:N")
        )
        layers.append(labels)
    if len(layers) > 1:
        return _finish(alt.LayerChart(layer=layers), theme)
    return _finish(chart, theme)


def result_chart(
    kind: str, x_title: str, y_title: str, xs: Sequence[object], ys: Sequence[float], theme: Theme
) -> alt.Chart | alt.LayerChart:
    """Chart of a chat result: `line` for a time series, `bar` for categories (ranked)."""
    temporal = bool(xs) and all(isinstance(x, date) for x in xs)
    values = [
        {"x": x.isoformat() if isinstance(x, date) else x, "y": y}
        for x, y in zip(xs, ys, strict=True)
    ]
    base = alt.Chart({"values": values})
    if kind == "line":
        x_type: Literal["temporal", "ordinal"] = "temporal" if temporal else "ordinal"
        chart = base.mark_line(point=True, color=theme.accent).encode(
            x=alt.X(field="x", type=x_type, title=x_title),
            y=alt.Y("y:Q", title=y_title),
            tooltip=[
                alt.Tooltip(field="x", type=x_type, title=x_title),
                alt.Tooltip("y:Q", title=y_title),
            ],
        )
    else:
        chart = base.mark_bar(color=theme.accent).encode(
            y=alt.Y("x:N", sort="-x", title=x_title),
            x=alt.X("y:Q", title=y_title),
            tooltip=[alt.Tooltip("x:N", title=x_title), alt.Tooltip("y:Q", title=y_title)],
        )
    config = altair_config(theme)
    finished: alt.Chart | alt.LayerChart = (
        chart.properties(height=280, width="container")
        .configure(background=config["background"], font=config["font"])
        .configure_view(stroke=None)
        .configure_axis(**config["axis"])
        .configure_axisX(**config["axisX"])
        .configure_axisY(**config["axisY"])
    )
    return finished
