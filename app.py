# dash 
from dash import Dash, html, dash_table, dcc, callback, Output, Input, State 
from dash.exceptions import PreventUpdate
import plotly.express as px
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
import pandas as pd

# utils
import mysql_utils as mysql
import traceback

# dash stylesheets
external_stylesheets = [dbc.themes.BOOTSTRAP]
app = Dash(__name__, external_stylesheets=external_stylesheets)

app.layout = dbc.Container([
    # Title
    dbc.Row([
        html.Div('Academic World Dashboard', className="text-primary text-center fs-1 mb-4 mt-3")
    ]),

    # Main Widgets Row
    dbc.Row([
        # Widget 1: Top 10 Topics by Publications with Year Filter
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("Top 10 Topics by Publications", className="text-center mb-0")
                ]),
                dbc.CardBody([
                    html.Div([
                        dbc.Label("Select Year:"),
                        dcc.Dropdown(
                            id='year-dropdown',
                            placeholder="Select a year (All Years if empty)...",
                            className="mb-3",
                            clearable=True
                        ),
                        dash_table.DataTable(
                            id='top-topics-table',
                            columns=[
                                {'name': 'Rank', 'id': 'rank', 'type': 'numeric'},
                                {'name': 'Topic', 'id': 'topic'},
                                {'name': 'Publications', 'id': 'publication_count', 'type': 'numeric'}
                            ],
                            style_cell={'textAlign': 'left'},
                            style_data_conditional=[
                                {
                                    'if': {'row_index': 0},
                                    'backgroundColor': '#FFD700',
                                    'color': 'black',
                                    'fontWeight': 'bold'
                                },
                                {
                                    'if': {'row_index': 1},
                                    'backgroundColor': '#C0C0C0',
                                    'color': 'black',
                                    'fontWeight': 'bold'
                                },
                                {
                                    'if': {'row_index': 2},
                                    'backgroundColor': '#CD7F32',
                                    'color': 'white',
                                    'fontWeight': 'bold'
                                }
                            ],
                            style_header={
                                'backgroundColor': '#007bff',
                                'color': 'white',
                                'fontWeight': 'bold'
                            },
                            page_size=10
                        )
                    ])
                ])
            ])
        ], width=6),

        # Widget 3: Update Faculty Research Interest
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("Update Faculty Research Interest", className="text-center mb-0")
                ]),
                dbc.CardBody([
                    dbc.Form([
                        dbc.Label("Select Faculty:"),
                        dcc.Dropdown(
                            id="faculty-dropdown",
                            placeholder="Select a faculty member...",
                            className="mb-2",
                            searchable=True,
                            optionHeight=50
                        ),
                        dbc.Label("New Research Interest:"),
                        dbc.Input(
                            id="new-research-interest", 
                            type="text", 
                            placeholder="Enter new research interest/keyword...",
                            className="mb-2"
                        ),
                        dbc.Button("Update Research Interest", id="update-interest-btn", color="warning", n_clicks=0)
                    ]),
                    html.Div(id="update-interest-result", className="mt-2")
                ])
            ])
        ], width=6),
    ], className="mb-4"),

    # Widget 2: University Faculty Distribution
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("Top Universities by Faculty Count", className="text-center mb-0")
                ]),
                dbc.CardBody([
                    dcc.Graph(id="university-faculty-chart")
                ])
            ])
        ], width=6),
    ], className="mb-4"),

    # Auto-refresh interval
    dcc.Interval(
        id='interval-component',
        interval=30*1000,  # Update every 30 seconds
        n_intervals=0
    )
], fluid=True)

# Load year dropdown options
@callback(
    Output('year-dropdown', 'options'),
    [Input('interval-component', 'n_intervals')]
)
def load_year_dropdown(n):
    try:
        years = mysql.get_publication_years()
        return [{'label': str(year), 'value': year} for year in sorted(years, reverse=True)]
    except Exception as e:
        print(f"Error loading years: {e}")
        return []

# Widget 1: Top 10 Topics by Publications with Year Filter
@callback(
    Output('top-topics-table', 'data'),
    [Input('year-dropdown', 'value'),
     Input('interval-component', 'n_intervals')]
)
def update_top_topics_table(selected_year, n):
    try:
        data = mysql.get_top_topics_by_publications_with_year(selected_year)
        # Add ranking
        for i, row in enumerate(data):
            row['rank'] = i + 1
        return data
    except Exception as e:
        print(f"Error updating top topics table: {e}")
        return []

# Widget 2: University Faculty Chart
@callback(
    Output('university-faculty-chart', 'figure'),
    [Input('interval-component', 'n_intervals')]
)
def update_university_chart(n):
    try:
        data = mysql.get_university_faculty_counts()
        df = pd.DataFrame(data)
        if not df.empty:
            fig = px.bar(df, x='faculty_count', y='university', 
                        orientation='h',
                        title="Faculty Distribution by University",
                        labels={'faculty_count': 'Number of Faculty', 'university': 'University'})
            fig.update_layout(height=400)
            return fig
        else:
            return px.bar(title="No data available")
    except Exception as e:
        print(f"Error updating university chart: {e}")
        return px.bar(title="Error loading data")

# Load faculty dropdown
@callback(
    Output('faculty-dropdown', 'options'),
    [Input('interval-component', 'n_intervals')]
)
def load_faculty_dropdown(n):
    try:
        faculty_list = mysql.get_faculty_list()
        return [{'label': f['name'], 'value': f['id']} for f in faculty_list]
    except Exception as e:
        print(f"Error loading faculty dropdown: {e}")
        return []

# Widget 3: Update Faculty Research Interest
@callback(
    Output('update-interest-result', 'children'),
    [Input('update-interest-btn', 'n_clicks')],
    [State('faculty-dropdown', 'value'),
     State('new-research-interest', 'value')]
)
def update_faculty_research_interest_callback(n_clicks, faculty_id, new_interest):
    if n_clicks == 0:
        return ""
    
    if not all([faculty_id, new_interest]):
        return dbc.Alert("Please select faculty and enter research interest", color="warning")
    
    try:
        # Fixed: Use mysql instead of mongodb
        success = mysql.update_faculty_research_interest(faculty_id, new_interest.strip())
        if success:
            return dbc.Alert("Research interest updated successfully!", color="success")
        else:
            return dbc.Alert("Failed to update research interest", color="danger")
    except Exception as e:
        return dbc.Alert(f"Error: {str(e)}", color="danger")

if __name__ == '__main__':
    print("Starting Dash app...")
    print("Try accessing the app at:")
    print("- http://localhost:8050")
    print("- http://127.0.0.1:8050")
    
    app.run(debug=True, host='127.0.0.1', port=8050)