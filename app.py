# dash 
from dash import Dash, html, dash_table, dcc, callback, Output, Input, State 
from dash.exceptions import PreventUpdate
import plotly.express as px
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
import pandas as pd
import networkx as nx
from math import sqrt

# utils
import mysql_utils as mysql
import mongodb_utils as mongodb
import neo4j_utils as neo4j
import traceback

external_stylesheets = [dbc.themes.BOOTSTRAP]
app = Dash(__name__, external_stylesheets = external_stylesheets)

app.layout = dbc.Container([
    dbc.Row([
        html.Div('Academic World Dashboard', className = "text-primary text-center fs-1 mb-4 mt-3")
    ]),

    dbc.Row([
        # Widget 1: Top 10 Topics by Publications with Year Filter
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("Top 10 Topics by Publications", className = "text-center mb-0"),
                    html.Small("(Data from MYSQL)", className = "text-muted")
                ]),
                dbc.CardBody([
                    html.Div([
                        dbc.Label("Select Year:"),
                        dcc.Dropdown(
                            id = 'year-dropdown',
                            placeholder = "Select a year (All Years if empty)...",
                            className = "mb-3",
                            clearable = True
                        ),
                        dash_table.DataTable(
                            id = 'top-topics-table',
                            columns = [
                                {'name': 'Rank', 'id': 'rank', 'type': 'numeric'},
                                {'name': 'Topic', 'id': 'topic'},
                                {'name': 'Publications', 'id': 'publication_count', 'type': 'numeric'}
                            ],
                            style_cell = {'textAlign': 'left'},
                            style_data_conditional = [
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
                            style_header = {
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

        # Widget 2: University Faculty Distribution
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("Top Universities by Faculty Count", className = "text-center mb-0"),
                    html.Small("(Data from MYSQL)", className = "text-muted")
                ]),
                dbc.CardBody([
                    dcc.Graph(id = "university-faculty-chart")
                ])
            ])
        ], width = 6),
    ], className = "mb-4"),

    dbc.Row([
        # Widget 3: Update Faculty Research Interest (MySQL)
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("Update Faculty Research Interest", className = "text-center mb-0"),
                    html.Small("(Data from MYSQL)", className = "text-muted")
                ]),
                dbc.CardBody([
                    dbc.Form([
                        dbc.Label("Select Faculty:"),
                        dcc.Dropdown(
                            id = "faculty-dropdown",
                            placeholder = "Select a faculty member...",
                            className = "mb-2",
                            searchable = True,
                            optionHeight = 50
                        ),
                        html.Div([
                            html.Strong("Current Research Interest: "),
                            html.Span(id="current-research-interest", className="ms-2")
                        ], className="mb-3 p-2 bg-light rounded"),
                        dbc.Label("New Research Interest:"),
                        dbc.Input(
                            id = "new-research-interest", 
                            type = "text", 
                            placeholder = "Enter new research interest/keyword...",
                            className = "mb-2"
                        ),
                        dbc.Button("Update Research Interest", id = "update-interest-btn", color = "warning", n_clicks = 0)
                    ]),
                    html.Div(id = "update-interest-result", className = "mt-2")
                ])
            ])
        ], width=6),

        # Widget 4: Update Faculty University (MySQL)
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("Update Faculty University", className="text-center mb-0"),
                    html.Small("(Data from MYSQL)", className="text-muted")
                ]),
                dbc.CardBody([
                    dbc.Form([
                        dbc.Label("Select Faculty:"),
                        dcc.Dropdown(
                            id="faculty-university-dropdown",
                            placeholder="Select a faculty member...",
                            className="mb-2",
                            searchable=True,
                            optionHeight=50
                        ),
                        html.Div([
                            html.Strong("Current University: "),
                            html.Span(id="current-university", className="ms-2")
                        ], className="mb-3 p-2 bg-light rounded"),
                        dbc.Label("New University:"),
                        dcc.Dropdown(
                            id="new-university",
                            placeholder="Select a university...",
                            className="mb-2"
                        ),
                        dbc.Button("Update University", 
                                 id="update-university-btn", 
                                 color="primary", 
                                 n_clicks=0,
                                 className="w-100")
                    ]),
                    html.Div(id="update-university-result", className="mt-2")
                ])
            ])
        ], width=6),
    ], className = "mb-4"),

    dbc.Row([
        # Widget 5: Top Faculty by Keyword (MongoDB)
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("Top Faculty by Research Keyword", className = "text-center mb-0"),
                    html.Small("(Data from MongoDB)", className = "text-muted")
                ]),
                dbc.CardBody([
                    html.Div([
                        dbc.Label("Select Research Keyword:"),
                        dcc.Dropdown(
                            id = 'keyword-dropdown',
                            placeholder = "Select a research keyword...",
                            className = "mb-3",
                            searchable = True
                        ),
                        html.Div(id = "keyword-stats", className = "mb-3"),
                        dash_table.DataTable(
                            id = 'top-faculty-table',
                            columns = [
                                {'name': 'Rank', 'id': 'rank', 'type': 'numeric'},
                                {'name': 'Faculty Name', 'id': 'name'},
                                {'name': 'Affiliation', 'id': 'affiliation'},
                                {'name': 'Keyword Score', 'id': 'keyword_score', 'type': 'numeric'},
                                {'name': 'Email', 'id': 'email'},
                                {'name': 'Phone', 'id': 'phone'}
                            ],
                            style_cell = {
                                'textAlign': 'left',
                                'fontSize': '12px',
                                'fontFamily': 'Arial'
                            },
                            style_data_conditional = [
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
                            style_header = {
                                'backgroundColor': '#28a745',
                                'color': 'white',
                                'fontWeight': 'bold',
                                'fontSize': '12px'
                            },
                            style_table = {'overflowX': 'auto'},
                            page_size = 10,
                            tooltip_data = [
                                {
                                    column: {'value': str(value), 'type': 'markdown'}
                                    for column, value in row.items()
                                } for row in []
                            ],
                            tooltip_duration = None
                        )
                    ])
                ])
            ])
        ], width = 6),
    ], className = "mb-4"),

    dbc.Row([
        # Widget 5: Keyword Popularity Across Universities (MongoDB)
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("Keyword Popularity Across Universities", className = "text-center mb-0"),
                    html.Small("(Data from MongoDB)", className = "text-muted")
                ]),
                dbc.CardBody([
                    html.Div([
                        dbc.Label("Select Research Keyword:"),
                        dcc.Dropdown(
                            id = 'viz-keyword-dropdown',
                            placeholder = "Select a keyword to visualize...",
                            className = "mb-3",
                            searchable = True
                        ),
                        html.Div(id = "keyword-publication-stats", className = "mb-3"),
                        dbc.Tabs([
                            dbc.Tab(label = "Bar Chart", tab_id = "bar-chart"),
                            dbc.Tab(label = "Data Table", tab_id = "data-table"),
                        ], id = "viz-tabs", active_tab = "bar-chart"),
                        html.Div(id = "viz-tab-content", className = "mt-3")
                    ])
                ])
            ])
        ], width = 12),
    ], className = "mb-4"),

    # Widget 6: University Keyword Clusters Visualization (Neo4j)
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader([
                    html.H4("University Keyword Clusters", className="text-center mb-0"),
                    html.Small("(Data from Neo4j)", className="text-muted")
                ]),
                dbc.CardBody([
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Select Research Keyword:"),
                                dcc.Dropdown(
                                    id='cluster-keyword-dropdown',
                                    placeholder="Select a keyword to cluster universities...",
                                    searchable=True
                                )
                            ], width=6),
                            dbc.Col([
                                dbc.Label("Minimum Score:"),
                                dcc.Slider(
                                    id='min-score-slider',
                                    min=0,
                                    max=1,
                                    step=0.1,
                                    value=0.2,
                                    marks={i/10: f'{i/10:.1f}' for i in range(0, 11, 2)},
                                    tooltip={"placement": "bottom", "always_visible": True}
                                )
                            ], width=6)
                        ], className="mb-3"),
                        
                        html.Div(id="university-cluster-stats", className="mb-3"),
                        html.Div([
                            dbc.Tabs([
                                dbc.Tab(label="Network View", tab_id="network-tab"),
                                dbc.Tab(label="Rankings", tab_id="rankings-tab")
                            ], id="university-cluster-tabs", active_tab="network-tab"),
                            html.Div(id="university-cluster-content", className="mt-3")
                        ])
                    ])
                ])
            ])
        ], width=12),
    ], className="mb-4"),

    # Auto-refresh interval
    dcc.Interval(
        id = 'interval-component',
        interval = 30*1000,  # Update every 30 seconds
        n_intervals = 0
    )
], fluid = True)

# Widget 1: Top 10 Topics by Publications with Year Filter (MySQL)
@callback(
    Output('year-dropdown', 'options'),
    [Input('interval-component', 'n_intervals')]
)
def load_year_dropdown(n):
    try:
        years = mysql.get_publication_years()
        return [{'label': str(year), 'value': year} for year in sorted(years, reverse = True)]
    except Exception as e:
        print(f"Error loading years: {e}")
        return []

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

# Widget 2: University Faculty Chart (MySQL)
@callback(
    Output('university-faculty-chart', 'figure'),
    [Input('interval-component', 'n_intervals')]
)
def update_university_chart(n):
    try:
        data = mysql.get_university_faculty_counts()
        df = pd.DataFrame(data)
        if not df.empty:
            fig = px.bar(df, x = 'faculty_count', y = 'university', 
                        orientation = 'h',
                        title = "Faculty Distribution by University",
                        labels = {'faculty_count': 'Number of Faculty', 'university': 'University'})
            fig.update_layout(height=400)
            return fig
        else:
            return px.bar(title = "No data available")
    except Exception as e:
        print(f"Error updating university chart: {e}")
        return px.bar(title = "Error loading data")

# Widget 3: Update Faculty Research Interest (MySQL)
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

@callback(
    Output('current-research-interest', 'children'),
    [Input('faculty-dropdown', 'value')]
)
def update_current_research_interest(faculty_id):
    if not faculty_id:
        return "Select a faculty member to view their current research interest"
    try:
        interest = mysql.get_faculty_research_interest(faculty_id)
        return interest if interest else "No research interest set"
    except Exception as e:
        print(f"Error loading research interest: {e}")
        return "Error loading research interest"

@callback(
    [Output('update-interest-result', 'children'),
     Output('current-research-interest', 'children', allow_duplicate=True)],
    [Input('update-interest-btn', 'n_clicks')],
    [State('faculty-dropdown', 'value'),
     State('new-research-interest', 'value')],
    prevent_initial_call=True
)
def update_faculty_research_interest_callback(n_clicks, faculty_id, new_interest):
    if n_clicks == 0:
        return "", dash.no_update

    if not all([faculty_id, new_interest]):
        return dbc.Alert("Please select faculty and enter research interest", color = "warning"), dash.no_update

    try:
        success = mysql.update_faculty_research_interest(faculty_id, new_interest.strip())
        if success:
            # Get the updated research interest
            updated_interest = mysql.get_faculty_research_interest(faculty_id)
            return dbc.Alert("Research interest updated successfully!", color = "success"), updated_interest
        else:
            return dbc.Alert("Failed to update research interest", color = "danger"), dash.no_update
    except Exception as e:
        return dbc.Alert(f"Error: {str(e)}", color = "danger"), dash.no_update

# Widget 4: Top Faculty by Keyword (MongoDB)
@callback(
    Output('keyword-dropdown', 'options'),
    [Input('interval-component', 'n_intervals')]
)
def load_keyword_dropdown(n):
    try:
        keywords = mongodb.get_all_keywords()
        return [{'label': keyword, 'value': keyword} for keyword in keywords]
    except Exception as e:
        print(f"Error loading keywords: {e}")
        return []

@callback(
    [Output('top-faculty-table', 'data'),
     Output('keyword-stats', 'children')],
    [Input('keyword-dropdown', 'value')]
)
def update_faculty_by_keyword(selected_keyword):
    if not selected_keyword:
        return [], ""
    
    try:
        faculty_data = mongodb.get_top_faculty_by_keyword(selected_keyword)

        stats = mongodb.get_faculty_keyword_stats(selected_keyword)

        if stats:
            stats_component = dbc.Row([
                dbc.Col([
                    dbc.Badge(f"Total Faculty: {stats.get('total_faculty', 0)}", color = "info", className = "me-2"),
                    dbc.Badge(f"Avg Score: {stats.get('avg_score', 0)}", color = "secondary", className = "me-2"),
                    dbc.Badge(f"Max Score: {stats.get('max_score', 0)}", color = "success", className = "me-2"),
                    dbc.Badge(f"Min Score: {stats.get('min_score', 0)}", color = "warning")
                ])
            ])
        else:
            stats_component = ""

        return faculty_data, stats_component

    except Exception as e:
        print(f"Error updating faculty by keyword: {e}")
        traceback.print_exc()
        return [], dbc.Alert("Error loading faculty data", color = "danger")

# Widget 5: Keyword Popularity Across Universities (MongoDB)
@callback(
    Output('viz-keyword-dropdown', 'options'),
    [Input('interval-component', 'n_intervals')]
)
def load_viz_keyword_dropdown(n):
    try:
        keywords = mongodb.get_publication_keywords()
        if not keywords:
            keywords = mongodb.get_all_keywords()
        return [{'label': keyword, 'value': keyword} for keyword in keywords]
    except Exception as e:
        print(f"Error loading visualization keywords: {e}")
        return []

@callback(
    [Output('viz-tab-content', 'children'),
     Output('keyword-publication-stats', 'children')],
    [Input('viz-keyword-dropdown', 'value'),
     Input('viz-tabs', 'active_tab')]
)
def update_keyword_popularity_visualization(selected_keyword, active_tab):
    if not selected_keyword:
        return html.Div("Please select a keyword to view data."), ""

    try:
        data = mongodb.get_keyword_popularity_by_university(selected_keyword)
        if not data:
            data = mongodb.get_keyword_popularity_via_faculty(selected_keyword)
            data_source = "faculty"
        else:
            data_source = "publications"

        if data_source == "publications":
            stats = mongodb.get_keyword_publication_stats(selected_keyword)
        else:
            stats = {}

        if stats:
            stats_component = dbc.Row([
                dbc.Col([
                    dbc.Badge(f"Total Publications: {stats.get('total_publications', 0)}", color = "info", className = "me-2"),
                    dbc.Badge(f"Universities: {stats.get('unique_universities', 0)}", color = "secondary", className = "me-2"),
                    dbc.Badge(f"Total Citations: {stats.get('total_citations', 0)}", color = "success", className = "me-2"),
                    dbc.Badge(f"Avg Year: {stats.get('avg_year', 0)}", color = "warning")
                ])
            ])
        else:
            stats_component = dbc.Alert(f"Showing data based on {data_source}", color = "info", className = "mb-0")

        if not data:
            return dbc.Alert("No data found for this keyword.", color = "warning"), stats_component

        if active_tab == "bar-chart":
            df = pd.DataFrame(data)

            if data_source == "publications":
                y_column = 'publication_count'
                y_label = 'Number of Publications'
                title = f"Publications containing '{selected_keyword}' by University"
            else:
                y_column = 'faculty_count'
                y_label = 'Number of Faculty'
                title = f"Faculty researching '{selected_keyword}' by University"

            fig = px.bar(
                df,
                x = 'university',
                y = y_column,
                title = title,
                labels = {'university': 'University', y_column: y_label},
                color = y_column,
                color_continuous_scale = 'viridis'
            )

            fig.update_layout(
                height = 600,
                showlegend = False,
                xaxis = {'categoryorder': 'total descending'}
            )

            content = dcc.Graph(figure = fig)

        else:
            if data_source == "publications":
                columns = [
                    {'name': 'Rank', 'id': 'rank', 'type': 'numeric'},
                    {'name': 'University', 'id': 'university'},
                    {'name': 'Publications', 'id': 'publication_count', 'type': 'numeric'},
                    {'name': 'Avg Score', 'id': 'avg_keyword_score', 'type': 'numeric'}
                ]
            else:
                columns = [
                    {'name': 'Rank', 'id': 'rank', 'type': 'numeric'},
                    {'name': 'University', 'id': 'university'},
                    {'name': 'Faculty Count', 'id': 'faculty_count', 'type': 'numeric'},
                    {'name': 'Avg Score', 'id': 'avg_score', 'type': 'numeric'}
                ]

            content = dash_table.DataTable(
                data = data,
                columns = columns,
                style_cell = {'textAlign': 'left'},
                style_data_conditional = [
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
                style_header = {
                    'backgroundColor': '#17a2b8',
                    'color': 'white',
                    'fontWeight': 'bold'
                },
                page_size = 15,
                sort_action = "native"
            )

        return content, stats_component

    except Exception as e:
        print(f"Error updating keyword popularity visualization: {e}")
        traceback.print_exc()
        error_msg = dbc.Alert("Error loading keyword popularity data", color = "danger")
        return error_msg, ""

# Widget 6: University Keyword Clusters Callbacks (Neo4j)

# Load keywords available for clustering
@callback(
    Output('cluster-keyword-dropdown', 'options'),
    [Input('interval-component', 'n_intervals')]
)
def load_cluster_keyword_dropdown(n):
    try:
        keywords = neo4j.get_available_keywords_for_clustering()
        return [{'label': keyword, 'value': keyword} for keyword in keywords]
    except Exception as e:
        print(f"Error loading cluster keywords: {e}")
        return []

# Load university cluster statistics
@callback(
    Output('university-cluster-stats', 'children'),
    [Input('cluster-keyword-dropdown', 'value')]
)
def load_university_cluster_stats(selected_keyword):
    # This function now returns an empty string to remove all statistics badges
    return ""

# Show/hide faculty details container and update cluster content
@callback(
    Output('university-cluster-content', 'children'),
    [Input('university-cluster-tabs', 'active_tab'),
     Input('cluster-keyword-dropdown', 'value'),
     Input('min-score-slider', 'value')]
)
def update_university_clustering_content(active_tab, selected_keyword, min_score):
    if not selected_keyword:
        return html.Div("Please select a keyword to view university clusters.")
    
    try:
        # Get university data for the keyword
        university_data = neo4j.get_university_keyword_clusters(selected_keyword, min_score, 20)
        
        if not university_data:
            no_data_msg = dbc.Alert(f"No universities found for keyword '{selected_keyword}' with minimum score {min_score}. Try lowering the minimum score.", color="warning")
            return no_data_msg, {"display": "none"}, []
        
        if active_tab == "network-tab":
            # Create network visualization
            try:
                network_data = neo4j.get_university_keyword_network(selected_keyword, min_faculty=1)  # Using default min_faculty value
                
                if not network_data['nodes'] or len(network_data['nodes']) < 2:
                    tab_content = dbc.Alert("Not enough universities to create a network. Try lowering the minimum score.", color="warning")
                else:
                    # Create network graph using NetworkX for layout
                    G = nx.Graph()
                    
                    # Add keyword as a central node
                    keyword_id = f"keyword_{selected_keyword.lower().replace(' ', '_')}"
                    G.add_node(keyword_id, label=selected_keyword, type='keyword', size=10)
                    
                    # Add university nodes
                    for node in network_data['nodes']:
                        G.add_node(node['id'], **node)
                        # Connect each university to the keyword
                        G.add_edge(keyword_id, node['id'], weight=node['avg_score'], type='keyword_connection')
                    
                    # Add similarity edges between universities
                    for edge in network_data['edges']:
                        G.add_edge(edge['source'], edge['target'], weight=edge['weight'], type='similarity')
                    
                    # Use spring layout for positioning with the keyword at the center
                    if len(network_data['nodes']) > 1:
                        pos = nx.spring_layout(G, k=3, iterations=50, center=[0.5, 0.5], scale=0.8)
                        # Position the keyword at the center
                        pos[keyword_id] = [0.5, 0.5]
                    else:
                        pos = {network_data['nodes'][0]['id']: (0.4, 0.5), keyword_id: (0.6, 0.5)}
                    
                    # Create edge traces for different types of edges
                    similarity_edge_x = []
                    similarity_edge_y = []
                    keyword_edge_x = []
                    keyword_edge_y = []
                    
                    for edge in G.edges(data=True):
                        source, target, data = edge
                        if source in pos and target in pos:
                            x0, y0 = pos[source]
                            x1, y1 = pos[target]
                            
                            if data.get('type') == 'keyword_connection':
                                keyword_edge_x.extend([x0, x1, None])
                                keyword_edge_y.extend([y0, y1, None])
                            else:  # similarity edge
                                similarity_edge_x.extend([x0, x1, None])
                                similarity_edge_y.extend([y0, y1, None])
                    
                    # Trace for similarity edges (between universities)
                    similarity_edge_trace = go.Scatter(
                        x=similarity_edge_x, y=similarity_edge_y,
                        line=dict(width=1, color='#888'),
                        hoverinfo='none',
                        mode='lines',
                        name='University Similarity'
                    )
                    
                    # Trace for keyword connections (from keyword to universities)
                    keyword_edge_trace = go.Scatter(
                        x=keyword_edge_x, y=keyword_edge_y,
                        line=dict(width=1, color='#FF7F0E', dash='dot'),
                        hoverinfo='none',
                        mode='lines',
                        name='Keyword Connection'
                    )
                    
                    # Create node traces for universities and keyword
                    univ_x = []
                    univ_y = []
                    univ_text = []
                    univ_size = []
                    univ_color = []
                    
                    keyword_x = []
                    keyword_y = []
                    keyword_text = []
                    
                    for node_id, node_data in G.nodes(data=True):
                        if node_id == keyword_id:
                            # This is the keyword node
                            x, y = pos[node_id]
                            keyword_x.append(x)
                            keyword_y.append(y)
                            keyword_text.append(f"<b>Keyword:</b> {node_data['label']}")
                        else:
                            # This is a university node
                            x, y = pos[node_id]
                            univ_x.append(x)
                            univ_y.append(y)
                            univ_text.append(
                                f"<b>{node_data['label']}</b><br>"
                                f"Faculty: {node_data.get('faculty_count', 'N/A')}<br>"
                                f"Avg Score: {node_data.get('avg_score', 'N/A'):.2f}<br>"
                                f"Total Score: {node_data.get('size', 'N/A'):.1f}"
                            )
                            # Scale node size based on total score
                            univ_size.append(max(15, min(60, node_data.get('size', 1) * 2)))
                            univ_color.append(node_data.get('avg_score', 0))
                    
                    # University nodes trace
                    univ_trace = go.Scatter(
                        x=univ_x, y=univ_y,
                        mode='markers+text',
                        hoverinfo='text',
                        text=[node['label'] for node in network_data['nodes'] if node['id'] in pos],
                        textposition="middle center",
                        textfont=dict(size=10, color='black'),
                        hovertext=univ_text,
                        name='Universities',
                        marker=dict(
                            showscale=True,
                            colorscale='Viridis',
                            reversescale=False,
                            color=univ_color,
                            size=univ_size,
                            colorbar=dict(
                                thickness=15,
                                len=0.5,
                                x=1.02,
                                title="Avg Score"
                            ),
                            line=dict(width=2, color='white')
                        )
                    )
                    
                    # Keyword node trace
                    keyword_trace = go.Scatter(
                        x=keyword_x, y=keyword_y,
                        mode='markers+text',
                        hoverinfo='text',
                        text=[selected_keyword],
                        textposition="top center",
                        textfont=dict(size=14, color='black', weight='bold'),
                        hovertext=keyword_text,
                        name='Keyword',
                        marker=dict(
                            symbol='diamond',
                            size=30,
                            color='#FF7F0E',  # Orange color for keyword
                            line=dict(width=2, color='black')
                        )
                    )
                    
                    # Create the figure with all traces
                    fig = go.Figure(data=[similarity_edge_trace, keyword_edge_trace, univ_trace, keyword_trace],
                                   layout=go.Layout(
                                        title=dict(
                                            text=f'University Clusters for "{selected_keyword}"<br><sub>Showing {len(network_data["nodes"])} universities with {len(network_data["edges"])} similarity connections</sub>',
                                            font=dict(size=16)
                                        ),
                                        showlegend=False,
                                        hovermode='closest',
                                        margin=dict(b=20,l=5,r=5,t=40),
                                        annotations=[
                                            dict(
                                                text=(
                                                    "<b>Network Legend:</b><br>"
                                                    "• Diamond node = Selected keyword<br>"
                                                    "• Circle nodes = Universities (size = total score)<br>"
                                                    "• Orange dotted lines = Connections to keyword<br>"
                                                    "• Gray lines = Similarity between universities"
                                                ),
                                                showarrow=False,
                                                xref="paper", yref="paper",
                                                x=0.005, y=-0.05,
                                                xanchor='left', yanchor='top',
                                                font=dict(size=11),
                                                align='left',
                                                bgcolor='rgba(255,255,255,0.8)',
                                                borderpad=4,
                                                borderwidth=1,
                                                bordercolor='#DDD'
                                            )
                                        ],
                                        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                                        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                                        height=700,
                                        plot_bgcolor='rgba(240,240,240,0.8)'
                                        ))
                    
                    tab_content = dcc.Graph(figure=fig, config={'displayModeBar': True})
                    
            except Exception as e:
                print(f"Error creating network visualization: {e}")
                # Fallback to showing data as cards
                cards = []
                for i, uni in enumerate(university_data[:10]):
                    color = "danger" if i == 0 else "warning" if i == 1 else "success" if i == 2 else "primary"
                    card = dbc.Card([
                        dbc.CardBody([
                            html.H5(uni['institute'], className="card-title"),
                            html.P([
                                f"Faculty: {uni['faculty_count']} | ",
                                f"Avg Score: {uni.get('avg_score', 0):.2f} | ",
                                f"Total Score: {uni.get('total_score', 0):.1f}"
                            ], className="card-text")
                        ])
                    ], color=color, outline=True, className="mb-2")
                    cards.append(card)
                
                tab_content = html.Div([
                    dbc.Alert("Network visualization unavailable. Showing university cards instead.", color="info"),
                    html.Div(cards)
                ])
                
        elif active_tab == "rankings-tab":
            # Show university rankings table
            for i, uni in enumerate(university_data):
                uni['rank'] = i + 1
            
            tab_content = dash_table.DataTable(
                data=university_data,
                columns=[
                    {'name': 'Rank', 'id': 'rank', 'type': 'numeric'},
                    {'name': 'Institute', 'id': 'institute'},
                    {'name': 'Faculty Count', 'id': 'faculty_count', 'type': 'numeric'},
                    {'name': 'Avg Score', 'id': 'avg_score', 'type': 'numeric'},
                    {'name': 'Max Score', 'id': 'max_score', 'type': 'numeric'}
                ],
                style_cell={
                    'textAlign': 'left',
                    'fontSize': '13px',
                    'fontFamily': 'Arial'
                },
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
                    'backgroundColor': '#dc3545',
                    'color': 'white',
                    'fontWeight': 'bold'
                },
                page_size=20,
                sort_action="native"
            )
        else:
            tab_content = html.Div("Unknown tab")
        
        return tab_content
    
    except Exception as e:
        print(f"Error updating university clustering content: {e}")
        traceback.print_exc()
        return dbc.Alert("Error loading university clustering data", color="danger"), {"display": "none"}, []



# Widget 4: Update Faculty University (MySQL) Callbacks
@callback(
    Output('faculty-university-dropdown', 'options'),
    [Input('interval-component', 'n_intervals')]
)
def load_faculty_university_dropdown(n):
    try:
        faculty_list = mysql.get_faculty_list()
        return [{'label': f['name'], 'value': f['id']} for f in faculty_list]
    except Exception as e:
        print(f"Error loading faculty dropdown: {e}")
        return []

@callback(
    Output('current-university', 'children'),
    [Input('faculty-university-dropdown', 'value')]
)
def update_current_university(faculty_id):
    if not faculty_id:
        return "Select a faculty member to view their current university"
    try:
        university = mysql.get_faculty_university(faculty_id)
        return university if university else "No university set"
    except Exception as e:
        print(f"Error loading university: {e}")
        return "Error loading university"

@callback(
    Output('new-university', 'options'),
    [Input('interval-component', 'n_intervals')]
)
def load_university_dropdown(n):
    try:
        university_list = mysql.get_university_list()
        return [{'label': u['name'], 'value': u['id']} for u in university_list]
    except Exception as e:
        print(f"Error loading university dropdown: {e}")
        return []

@callback(
    [Output('update-university-result', 'children'),
     Output('current-university', 'children', allow_duplicate=True)],
    [Input('update-university-btn', 'n_clicks')],
    [State('faculty-university-dropdown', 'value'),
     State('new-university', 'value')],
    prevent_initial_call=True
)
def update_faculty_university_callback(n_clicks, faculty_id, university_id):
    if n_clicks == 0:
        return "", dash.no_update

    if not all([faculty_id, university_id]):
        return dbc.Alert("Please select both faculty and university", color="warning"), dash.no_update

    try:
        success = mysql.update_faculty_university(faculty_id, university_id)
        if success:
            # Get the updated university name
            updated_university = mysql.get_faculty_university(faculty_id)
            return dbc.Alert("University updated successfully!", color="success"), updated_university
        else:
            return dbc.Alert("Failed to update university", color="danger"), dash.no_update
    except Exception as e:
        return dbc.Alert(f"Error: {str(e)}", color="danger"), dash.no_update


if __name__ == '__main__':
    print("Starting Dash app...")
    print("Try accessing the app at:")
    print("- http://localhost:8050")
    print("- http://127.0.0.1:8050")

    mysql.add_year_check_constraint()

    app.run(debug = True, host = '127.0.0.1', port=8050)