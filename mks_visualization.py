"""Plotly-Figuren der Demo: alle Achsen fest (`fixedrange`), damit Touch-Scrollen auf der Seite nicht am Diagramm hängen bleibt; Beschriftungen als Annotation."""

import plotly.graph_objects as go

import mks_constants as C
import mks_evaluation as V

_SPALTEN = (("highs_direkt", "HiGHS direkt", C.COLOR_HIGHS, 0.45), ("highs_umf", "HiGHS umformuliert", C.COLOR_HIGHS, 1.0),
            ("cpsat_direkt", "CP-SAT direkt", C.COLOR_CPSAT, 0.45), ("cpsat_umf", "CP-SAT umformuliert", C.COLOR_CPSAT, 1.0),
            ("aufz", "Aufzählung im Gitter", C.COLOR_AUFZ, 1.0))


def _fest(fig, hoehe=360):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=50, r=20, t=40, b=50), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return fig


def entscheidungsbild(ges):
    """Anteil der Instanzen, die jede Spalte innerhalb des Limits entschied (Zähler und Nenner im Hover), je m."""
    ms = sorted(ges)
    fig = go.Figure()
    for schl, name, farbe, alpha in _SPALTEN:
        y = [100.0 * ges[m][schl] / ges[m]["instanzen"] for m in ms]
        text = [f"{ges[m][schl]} von {ges[m]['instanzen']}" for m in ms]
        fig.add_bar(x=[f"m = {m} (n = {ges[m]['n']})" for m in ms], y=y, name=name, text=text, textposition="outside", hovertext=text, hoverinfo="text+name",
                    marker=dict(color=farbe, opacity=alpha, pattern_shape="" if alpha == 1.0 else "/"))
    fig.update_layout(barmode="group", yaxis=dict(title="entschiedene Instanzen (%)", range=[0, 118]), title="Wie viele Instanzen entscheidet jedes Verfahren innerhalb des Limits?")
    return _fest(fig, 380)


def aufzaehlbild(split, grenze=None):
    """Aufzählknoten je Instanz (nur fertige) gegen m, logarithmische Achse; die Deckel-Läufe (m = 6, 7) als Pfeil an der Untergrenze."""
    fig = go.Figure()
    for m in sorted({r["m"] for r in split}):
        ys = [r["enum"]["knoten"] for r in split if r["m"] == m and V.aufz_fertig(r)]
        fig.add_scatter(x=[f"m = {m}"] * len(ys), y=ys, mode="markers", name=f"m = {m}", marker=dict(color=C.COLOR_AUFZ, opacity=0.6, size=8), showlegend=False,
                        hovertemplate="%{y:,} Knoten<extra></extra>")
    for r in grenze or []:
        fig.add_scatter(x=[f"m = {r['m']}"], y=[r["knoten"]], mode="markers", marker=dict(color=C.COLOR_HIGHS, symbol="triangle-up", size=11), showlegend=False,
                        hovertemplate="Deckel erreicht: mindestens %{y:,} Knoten<extra></extra>")
    fig.update_layout(yaxis=dict(title="Aufzählknoten (log)", type="log"), title="Aufzählknoten je Instanz; Dreieck: Deckel erreicht (mindestens)")
    return _fest(fig)


def restklassenbild(a, dist):
    """Kürzeste bestellbare Menge je Rest modulo a₁ (nur für kleines a₁)."""
    fig = go.Figure(go.Bar(x=list(range(len(dist))), y=list(dist), marker_color=C.COLOR_LINIE, hovertemplate="Rest %{x}: %{y}<extra></extra>"))
    fig.update_layout(xaxis=dict(title=f"Rest r modulo {a[0]}"), yaxis=dict(title="kürzeste bestellbare Menge mit Rest r"),
                      title=f"Restklassen der Gebinde {', '.join(str(v) for v in a)}: F = größte Menge − {a[0]}")
    return _fest(fig, 300)
