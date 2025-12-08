import subprocess
import pandas as pd
import dash
from dash import dcc, html, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
import os

# ============================================================
# FILE PATHS
# ============================================================

OUTPUT_DIR = "output"
PATH_ALL = os.path.join(OUTPUT_DIR, "sec_all_tickers.csv")
PATH_REV = os.path.join(OUTPUT_DIR, "sec_revenue_screened.csv")
PATH_ENR = os.path.join(OUTPUT_DIR, "sec_revenue_screened_with_pe.csv")
PATH_FINAL = os.path.join(OUTPUT_DIR, "final_screened_with_research.csv")
PATH_WL_SNAP = os.path.join(OUTPUT_DIR, "watchlist_snapshot.csv")
PATH_WL_SIG = os.path.join(OUTPUT_DIR, "watchlist_signals.csv")

ENGINE_PATH = r"E:\AI_Engine\engine_v4\engine.py"   # <-- YOUR CONFIRMED PATH


# ============================================================
# LOAD DATA FUNCTIONS
# ============================================================

def load_data():
    try:
        df_signals = pd.read_csv(PATH_WL_SIG)
    except:
        df_signals = pd.DataFrame()

    try:
        df_rev = pd.read_csv(PATH_REV)
    except:
        df_rev = pd.DataFrame()

    try:
        df_final = pd.read_csv(PATH_FINAL)
    except:
        df_final = pd.DataFrame()

    return df_signals, df_rev, df_final


# ============================================================
# DASH APP SETUP (Lux Theme)
# ============================================================

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.LUX],
    suppress_callback_exceptions=True
)
server = app.server


# ============================================================
# NAVIGATION BAR
# ============================================================

navbar = dbc.NavbarSimple(
    brand="AI Investment Dashboard v4.0",
    color="primary",
    dark=True,
    fluid=True,
    children=[
        dbc.Button("Run Engine v4.0", id="run-engine-btn", color="light", outline=True),
        dbc.Toast(
            "Engine Started...",
            id="engine-toast",
            header="System",
            icon="success",
            dismissable=True,
            is_open=False,
            duration=4000,
            style={"position": "fixed", "top": 90, "right": 10}
        )
    ]
)


# ============================================================
# TABS DEFINITION
# ============================================================

tabs = dbc.Tabs(
    [
        dbc.Tab(label="Overview", tab_id="tab-overview"),
        dbc.Tab(label="Signals & Watchlist", tab_id="tab-signals"),
        dbc.Tab(label="Fundamentals", tab_id="tab-fund"),
        dbc.Tab(label="Valuation", tab_id="tab-val"),
        dbc.Tab(label="Risk", tab_id="tab-risk"),
        dbc.Tab(label="Company Details", tab_id="tab-details"),
    ],
    id="tabs",
    active_tab="tab-overview"
)


# ============================================================
# LAYOUT
# ============================================================

app.layout = dbc.Container(
    [
        dcc.Interval(id="auto-refresh", interval=60000, n_intervals=0),  # auto-refresh every 60 sec
        navbar,
        html.Br(),
        tabs,
        html.Div(id="tab-content"),
    ],
    fluid=True
)


# ============================================================
# CALLBACK: RUN ENGINE BUTTON
# ============================================================

@app.callback(
    Output("engine-toast", "is_open"),
    Input("run-engine-btn", "n_clicks"),
    prevent_initial_call=True
)
def run_engine(n):
    if n:
        subprocess.Popen(["python", ENGINE_PATH], shell=True)
        return True
    return False


# ============================================================
# CALLBACK: TAB CONTENT
# ============================================================

@app.callback(
    Output("tab-content", "children"),
    Input("tabs", "active_tab"),
    Input("auto-refresh", "n_intervals")
)
def render_tab(active, refresh_counter):
    df_signals, df_rev, df_final = load_data()

    # -----------------------------------------------------------
    # TAB 1 — OVERVIEW
    # -----------------------------------------------------------
    if active == "tab-overview":

        if df_signals.empty:
            return html.H4("No signals data found. Run Engine v4.0 first.")

        # BUY/HOLD/SELL count
        counts = df_signals["final_recommendation"].value_counts()

        fig_pie = px.pie(
            names=counts.index,
            values=counts.values,
            title="Recommendation Distribution",
            color=counts.index,
            color_discrete_map={"BUY": "green", "HOLD": "orange", "SELL": "red"}
        )

        return dbc.Row(
            [
                dbc.Col(dbc.Card(
                    dbc.CardBody([
                        html.H4("Signals Overview"),
                        html.P("Summary of BUY/HOLD/SELL signals from Engine v4.0."),
                        dcc.Graph(figure=fig_pie)
                    ])
                ), width=6),

                dbc.Col(dbc.Card(
                    dbc.CardBody([
                        html.H4("Latest Watchlist Scores"),
                        dash_table.DataTable(
                            data=df_signals.sort_values("score", ascending=False).to_dict("records"),
                            columns=[{"name": i, "id": i} for i in df_signals.columns],
                            page_size=10,
                            style_table={"overflowX": "auto"},
                        )
                    ])
                ), width=6)
            ]
        )

    # -----------------------------------------------------------
    # TAB 2 — SIGNALS & WATCHLIST
    # -----------------------------------------------------------
    if active == "tab-signals":

        if df_signals.empty:
            return html.H4("No signals found. Run Engine v4.0.")

        return dbc.Card(
            dbc.CardBody([
                html.H3("Watchlist Signals"),
                dash_table.DataTable(
                    id="signals-table",
                    data=df_signals.to_dict("records"),
                    columns=[{"name": col, "id": col} for col in df_signals.columns],
                    filter_action="native",
                    sort_action="native",
                    page_size=15,
                    style_table={"overflowX": "auto"}
                )
            ])
        )

    # -----------------------------------------------------------
    # TAB 3 — FUNDAMENTALS
    # -----------------------------------------------------------
    if active == "tab-fund":

        if df_rev.empty:
            return html.H4("No SEC fundamentals found.")

        fig_rev = px.scatter(
            df_rev,
            x="qoq_growth",
            y="yoy_growth",
            color="rev_flag",
            hover_data=["ticker"],
            title="Revenue Growth (QoQ vs YoY)"
        )

        return dbc.Card(dbc.CardBody([dcc.Graph(figure=fig_rev)]))

    # -----------------------------------------------------------
    # TAB 4 — VALUATION
    # -----------------------------------------------------------
    if active == "tab-val":

        if df_signals.empty:
            return html.H4("No signals. Run Engine.")

        fig_pe = px.histogram(
            df_signals,
            x="trailing_PE",
            nbins=30,
            title="Trailing P/E Distribution"
        )

        return dbc.Card(dbc.CardBody([dcc.Graph(figure=fig_pe)]))

    # -----------------------------------------------------------
    # TAB 5 — RISK
    # -----------------------------------------------------------
    if active == "tab-risk":

        if df_signals.empty:
            return html.H4("No signals found.")

        fig_risk = px.scatter(
            df_signals,
            x="beta",
            y="daily_volatility",
            color="final_recommendation",
            hover_data=["ticker"],
            title="Risk Map: Beta vs Volatility",
            color_discrete_map={"BUY": "green", "HOLD": "orange", "SELL": "red"}
        )

        return dbc.Card(dbc.CardBody([dcc.Graph(figure=fig_risk)]))

    # -----------------------------------------------------------
    # TAB 6 — COMPANY DETAILS
    # -----------------------------------------------------------
    if active == "tab-details":

        if df_signals.empty:
            return html.H4("Run engine to populate data.")

        return dbc.Card(
            dbc.CardBody([
                html.H3("Select Ticker"),
                dcc.Dropdown(
                    id="company-dropdown",
                    options=[{"label": t, "value": t} for t in df_signals["ticker"]],
                    value=df_signals["ticker"].iloc[0]
                ),
                html.Br(),
                html.Div(id="company-details-output")
            ])
        )

    return html.H4("Invalid tab.")


# ============================================================
# CALLBACK: COMPANY DETAILS
# ============================================================

@app.callback(
    Output("company-details-output", "children"),
    Input("company-dropdown", "value")
)
def show_company_details(ticker):
    if not ticker:
        return "Select a company."

    df_signals, df_rev, df_final = load_data()

    row = df_signals[df_signals["ticker"] == ticker]
    if row.empty:
        return "No data."

    r = row.iloc[0].to_dict()

    card = dbc.Card(
        dbc.CardBody([
            html.H3(f"{ticker} — Details"),
            html.Hr(),
            html.P(f"Name: {r.get('name')}"),
            html.P(f"Sector: {r.get('sector')}"),
            html.P(f"Industry: {r.get('industry')}"),
            html.P(f"Price: {r.get('price')}"),
            html.P(f"Score: {r.get('score')}"),
            html.P(f"Recommendation: {r.get('final_recommendation')}"),
            html.P(f"Valuation: {r.get('valuation_bucket')}"),
            html.P(f"Beta: {r.get('beta')}"),
            html.P(f"Volatility: {r.get('daily_volatility')}"),
            html.P(f"Trailing PE: {r.get('trailing_PE')}"),
            html.P(f"Forward PE: {r.get('forward_PE')}"),
        ])
    )

    return card


# ============================================================
# RUN APP
# ============================================================

if __name__ == "__main__":
    app.run_server(debug=True)
