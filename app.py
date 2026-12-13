import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, State, ctx

# ---------- 1. Datos ----------
metro = pd.read_csv("metrobus_limpio.csv")                 # columnas: anio, linea, afluencia
lineas = sorted(metro["linea"].unique(), key=lambda t: (len(t), t))   # Línea 1, Línea 2... en orden
anios = sorted(metro["anio"].unique())
TEMA = "plotly_dark"
BASE = dict(template=TEMA, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")   # fondo transparente
FONDO, TARJETA, TEXTO, ACENTO = "#0c1022", "#141a33", "#eef0fa", "#f4b942"

def fmt(n):
    return f"{n:,.0f}"

# ---------- 2. Piezas reutilizables ----------
def tarjeta(titulo, id_):
    return html.Div([html.Div(titulo, style={"fontSize": 13, "color": "#8c95b8"}),
                     html.Div(id=id_, style={"fontSize": 26, "fontWeight": 700, "color": ACENTO})],
                    style={"background": TARJETA, "padding": "14px 18px", "borderRadius": 12, "flex": "1", "minWidth": 170})

def vacia(mensaje):
    fig = go.Figure()
    fig.update_layout(**BASE, annotations=[dict(text=mensaje, showarrow=False, font=dict(size=18))],
                      xaxis_visible=False, yaxis_visible=False)
    return fig

def calcular(df, metrica):
    """Devuelve una tabla larga: anio, linea, valor, según la métrica elegida."""
    piv = df.pivot_table(index="anio", columns="linea", values="afluencia", aggfunc="sum")
    if metrica == "pct":                                   # qué parte del total de cada año es de cada línea
        piv = piv.div(piv.sum(axis=1), axis=0) * 100
    elif metrica == "crec":                                # cambio contra el año anterior
        piv = piv.pct_change() * 100
    elif metrica == "indice":                              # el primer año vale 100
        piv = piv / piv.iloc[0] * 100
    return piv.reset_index().melt(id_vars="anio", var_name="linea", value_name="valor").dropna()

ETIQUETA = {"total": "Personas", "pct": "% del total del año", "crec": "Cambio contra el año anterior (%)", "indice": "Índice (primer año = 100)"}

# ---------- 3. Diseño ----------
app = Dash(__name__)
server = app.server                                        # lo necesita Render

app.layout = html.Div(style={"background": FONDO, "color": TEXTO, "minHeight": "100vh", "padding": 20, "fontFamily": "Arial, sans-serif"}, children=[
    html.H1("Afluencia del Metrobús de la CDMX", style={"margin": "0 0 4px"}),
    html.P("Elige líneas, años y la forma de verlo. Todo se actualiza al instante.", style={"color": "#bcc3dd", "marginTop": 0}),

    # filtros
    html.Div([
        html.Div([html.B("Líneas"),
                  dcc.Checklist(id="f_lineas", options=lineas, value=lineas, inline=True, inputStyle={"marginLeft": 12, "marginRight": 5}, labelStyle={"color": TEXTO}),
                  html.Button("Todas", id="b_todas", n_clicks=0, style={"marginLeft": 12}),
                  html.Button("Ninguna", id="b_ninguna", n_clicks=0, style={"marginLeft": 6})], style={"marginBottom": 14}),
        html.Div([html.B("Años", style={"display": "block", "marginBottom": 12}),
                  dcc.RangeSlider(id="f_anios", min=min(anios), max=max(anios), step=1, value=[min(anios), max(anios)],
                                  marks={int(a): {"label": str(a), "style": {"color": TEXTO}} for a in anios}, allowCross=False, allow_direct_input=False)], style={"marginBottom": 14}),
        html.Div([html.B("Qué medir  "), dcc.RadioItems(id="f_metrica", value="total", inline=True, inputStyle={"marginLeft": 12, "marginRight": 5}, labelStyle={"color": TEXTO},
                  options=[{"label": "Total", "value": "total"}, {"label": "% del total", "value": "pct"},
                           {"label": "Crecimiento anual", "value": "crec"}, {"label": "Índice base 100", "value": "indice"}]),
                  html.B("   Tipo de gráfica  ", style={"marginLeft": 24}),
                  dcc.RadioItems(id="f_tipo", value="barras", inline=True, inputStyle={"marginLeft": 12, "marginRight": 5}, labelStyle={"color": TEXTO},
                  options=[{"label": "Barras", "value": "barras"}, {"label": "Líneas", "value": "lineas"}, {"label": "Área", "value": "area"}])]),
    ], style={"background": TARJETA, "padding": 16, "borderRadius": 12, "marginBottom": 16}),

    # tarjetas de resumen
    html.Div([tarjeta("Afluencia total", "k_total"), tarjeta("Línea líder", "k_lider"),
              tarjeta("Año con más afluencia", "k_anio"), tarjeta("Último año contra el anterior", "k_cambio")],
             style={"display": "flex", "gap": 12, "flexWrap": "wrap", "marginBottom": 16}),

    # pestañas
    dcc.Tabs(id="tabs", value="t_evo", colors={"border": "#272f55", "primary": ACENTO, "background": TARJETA}, children=[
        dcc.Tab(label="Evolución", value="t_evo", children=[dcc.Graph(id="g_evo")]),
        dcc.Tab(label="Comparar líneas", value="t_cmp", children=[
            html.P("Haz clic en una barra para ver el detalle de esa línea.", style={"color": "#bcc3dd"}),
            html.Div([dcc.Graph(id="g_rank", style={"flex": 1, "minWidth": 320}), dcc.Graph(id="g_share", style={"flex": 1, "minWidth": 320})],
                     style={"display": "flex", "flexWrap": "wrap"}),
            html.Div(id="detalle", style={"background": TARJETA, "padding": 14, "borderRadius": 12})]),
        dcc.Tab(label="Mapa de calor", value="t_calor", children=[dcc.Graph(id="g_calor")]),
        dcc.Tab(label="Animación", value="t_anim", children=[dcc.Graph(id="g_anim")]),
        dcc.Tab(label="Datos", value="t_datos", children=[
            html.Button("Descargar CSV", id="b_csv", n_clicks=0, style={"margin": "12px 0"}), dcc.Download(id="descarga"),
            html.Div(id="tabla")]),
    ]),
])

# ---------- 4. Funciones de apoyo para los callbacks ----------
def filtrar(sel, rango):
    return metro[metro["linea"].isin(sel) & metro["anio"].between(rango[0], rango[1])]

def tabla_html(df):
    """Una tabla sencilla con los datos filtrados."""
    d = df.sort_values(["anio", "linea"])
    celda = {"padding": "6px 14px", "borderBottom": "1px solid #272f55"}
    filas = [html.Tr([html.Td(int(r.anio), style=celda), html.Td(r.linea, style=celda), html.Td(fmt(r.afluencia), style={**celda, "textAlign": "right"})])
             for r in d.itertuples()]
    return html.Table([html.Thead(html.Tr([html.Th(c, style=celda) for c in ["Año", "Línea", "Afluencia"]])), html.Tbody(filas)], style={"borderCollapse": "collapse", "width": "100%", "maxWidth": 560})

# ---------- 5. Callbacks ----------
@app.callback(Output("f_lineas", "value"), Input("b_todas", "n_clicks"), Input("b_ninguna", "n_clicks"))
def botones(_a, _b):
    return [] if ctx.triggered_id == "b_ninguna" else lineas          # Todas / Ninguna

@app.callback(
    Output("k_total", "children"), Output("k_lider", "children"), Output("k_anio", "children"), Output("k_cambio", "children"),
    Output("g_evo", "figure"), Output("g_rank", "figure"), Output("g_share", "figure"), Output("g_calor", "figure"),
    Output("g_anim", "figure"), Output("tabla", "children"),
    Input("f_lineas", "value"), Input("f_anios", "value"), Input("f_metrica", "value"), Input("f_tipo", "value"),
)
def actualizar(sel, rango, metrica, tipo):
    df = filtrar(sel, rango)
    if df.empty:
        v = vacia("Elige al menos una línea")
        return "—", "—", "—", "—", v, v, v, v, v, "Sin datos"

    # tarjetas
    por_linea = df.groupby("linea")["afluencia"].sum().sort_values(ascending=False)
    por_anio = df.groupby("anio")["afluencia"].sum()
    k_total = fmt(df["afluencia"].sum())
    k_lider = f"{por_linea.index[0]} ({por_linea.iloc[0] / por_linea.sum():.0%})"
    k_anio = f"{por_anio.idxmax()}"
    if len(por_anio) > 1:
        k_cambio = f"{(por_anio.iloc[-1] / por_anio.iloc[-2] - 1):+.1%}"
    else:
        k_cambio = "—"

    # evolución
    largo = calcular(df, metrica)
    if largo.empty:
        evo = vacia("Con un solo año no se puede calcular el crecimiento")
    else:
        if tipo == "barras":
            evo = px.bar(largo, x="anio", y="valor", color="linea", barmode="group")
        elif tipo == "lineas":
            evo = px.line(largo, x="anio", y="valor", color="linea", markers=True)
        else:
            evo = px.area(largo, x="anio", y="valor", color="linea")
        evo.update_layout(**BASE, yaxis_title=ETIQUETA[metrica], xaxis=dict(dtick=1), legend_title="")

    # comparar
    rk = por_linea.sort_values().reset_index()
    rank = px.bar(rk, x="afluencia", y="linea", orientation="h", title="Ranking de líneas", text_auto=".3s")
    rank.update_layout(**BASE, yaxis_title="", xaxis_title="Personas", clickmode="event+select")
    share = px.pie(por_linea.reset_index(), names="linea", values="afluencia", hole=0.45, title="Parte del total")
    share.update_layout(**BASE)

    # mapa de calor (año contra línea)
    calor = px.imshow(calcular(df, metrica).pivot(index="linea", columns="anio", values="valor") if not largo.empty else
                      df.pivot_table(index="linea", columns="anio", values="afluencia", aggfunc="sum"),
                      text_auto=".3s", aspect="auto", color_continuous_scale="YlOrRd")
    calor.update_layout(**BASE, xaxis=dict(dtick=1), xaxis_title="Año", yaxis_title="", coloraxis_colorbar_title=ETIQUETA[metrica])

    # animación: una barra por línea que va cambiando de año en año
    tot = df.groupby(["anio", "linea"], as_index=False)["afluencia"].sum()
    anim = px.bar(tot, x="linea", y="afluencia", color="linea", animation_frame="anio", range_y=[0, tot["afluencia"].max() * 1.1])
    anim.update_layout(**BASE, showlegend=False, xaxis_title="", yaxis_title="Personas")

    return k_total, k_lider, k_anio, k_cambio, evo, rank, share, calor, anim, tabla_html(df)

@app.callback(Output("detalle", "children"), Input("g_rank", "clickData"), State("f_anios", "value"))
def detalle(click, rango):
    if not click:
        return "Todavía no has elegido ninguna línea."
    linea = click["points"][0]["y"]
    d = filtrar([linea], rango)
    mejor = d.loc[d["afluencia"].idxmax()]
    return f"{linea}: {fmt(d['afluencia'].sum())} personas entre {rango[0]} y {rango[1]}. Su mejor año fue {int(mejor['anio'])} con {fmt(mejor['afluencia'])}."

@app.callback(Output("descarga", "data"), Input("b_csv", "n_clicks"), State("f_lineas", "value"), State("f_anios", "value"), prevent_initial_call=True)
def descargar(_n, sel, rango):
    return dcc.send_data_frame(filtrar(sel, rango).to_csv, "metrobus_filtrado.csv", index=False)

if __name__ == "__main__":
    app.run(debug=True)
