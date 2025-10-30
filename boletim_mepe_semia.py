import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import sidrapy
import geopandas as gpd
import folium
import json
import streamlit.components.v1 as components
from matplotlib import cm
import os

#dados
df_bruto = sidrapy.get_table(
    table_code='5457', 
    territorial_level='3',
    ibge_territorial_code='all',
    period='2000-2024',
    variable='8331,216,214,215',
    classifications={'782': '40122,40124,40127,40106,40119,40139'}
) 

df_bruto.columns = df_bruto.iloc[0]
df_bruto = df_bruto[1:]
df_bruto.reset_index(drop=True, inplace=True)

df1 = df_bruto.pivot_table(
    index=['Unidade da Federação','Ano','Produto das lavouras temporárias e permanentes'], 
    columns='Variável', 
    values='Valor',
    aggfunc='first'
).reset_index()

df1.replace(to_replace=r'^\s*-\s*$', value=pd.NA, regex=True, inplace=True)
df1['Ano'] = df1['Ano'].astype(int)
df1['Quantidade produzida'] = df1['Quantidade produzida'].astype('Int64')
df1['Valor da produção'] = df1['Valor da produção'].astype('Int64')
df1['Área colhida'] = df1['Área colhida'].astype('Int64')
df1['Área plantada ou destinada à colheita'] = df1['Área plantada ou destinada à colheita'].astype('Int64')

#shp
BASE_DIR = os.path.dirname(__file__)
shapefile_path = os.path.join(BASE_DIR, "shp", "BR_UF_2022.shp")

gdf_estados = gpd.read_file(shapefile_path)
gdf_estados.rename(columns={'NM_UF': 'Unidade da Federação'}, inplace=True)

# Layout 
st.set_page_config(layout='wide')
st.title('Análise dos dados do Boletim')

st.sidebar.title('Filtros - Agricultura')

# Filtro de Ano
ano = st.sidebar.slider(
    'Selecione o intervalo de anos',
    min_value=int(df1['Ano'].min()),
    max_value=int(df1['Ano'].max()),
    value=(int(df1['Ano'].min()), int(df1['Ano'].max())),
    step=1
)

# Filtro de Estado
estado = st.sidebar.multiselect(
    'Selecione o(s) Estado(s)',
    sorted(df1['Unidade da Federação'].unique())
)

# Filtro de Produto
produto = st.sidebar.multiselect(
    'Selecione o(s) Produto(s) das lavouras',
    sorted(df1['Produto das lavouras temporárias e permanentes'].unique())
)

# Filtro de Variáveis
variaveis_disponiveis = ['Quantidade produzida', 'Valor da produção', 'Área colhida', 'Área plantada ou destinada à colheita']
variaveis_selecionadas = st.sidebar.multiselect(
    'Selecione a(s) Variável(is)',
    options=variaveis_disponiveis,
)

# Aplicar filtros
df_filtrado = df1.copy()
df_filtrado = df_filtrado[(df_filtrado['Ano'] >= ano[0]) & (df_filtrado['Ano'] <= ano[1])]

if estado:
    df_filtrado = df_filtrado[df_filtrado['Unidade da Federação'].isin(estado)]

if produto:
    df_filtrado = df_filtrado[df_filtrado['Produto das lavouras temporárias e permanentes'].isin(produto)]

# Abas
aba1, = st.tabs(['Agricultura'])

with aba1:
    st.title('Agricultura')
    st.markdown(
        """
        ### Análise geográfica da Agricultura por Estados  
        *Dados baseados no SIDRA-IBGE*
        """
    )

    # Merge com geometrias
    df_geo = df_filtrado.merge(
        gdf_estados[['Unidade da Federação', 'geometry']],
        on='Unidade da Federação',
        how='left'
    )

    # Mapa interativo
    if len(variaveis_selecionadas) == 1:
        variavel_mapa = variaveis_selecionadas[0]
        df_mapa = df_geo.groupby(['Unidade da Federação', 'geometry'])[variavel_mapa].sum().reset_index()
        df_mapa['valor_str'] = df_mapa[variavel_mapa].apply(
            lambda x: f"{x:,.0f}".replace(",", ".") if pd.notna(x) else "Sem dados"
        )

        gdf_geo = gpd.GeoDataFrame(df_mapa, geometry='geometry').to_crs(epsg=4326)
        geojson_data = json.loads(gdf_geo.to_json())

        m = folium.Map(location=[-14.2350, -51.9253], zoom_start=4)
        folium.Choropleth(
            geo_data=geojson_data,
            data=df_mapa,
            columns=['Unidade da Federação', variavel_mapa],
            key_on='feature.properties.Unidade da Federação',
            fill_color='Blues',
            fill_opacity=0.7,
            line_opacity=0.2,
            legend_name=variavel_mapa,
            highlight=True
        ).add_to(m)

        folium.GeoJson(
            geojson_data,
            style_function=lambda feature: {
                'fillColor': 'transparent',
                'color': 'black',
                'weight': 0.3,
                'fillOpacity': 0,
            },
            tooltip=folium.features.GeoJsonTooltip(
                fields=['Unidade da Federação', 'valor_str'],
                aliases=['Estado:', f'{variavel_mapa}:'],
                localize=True,
                sticky=True,
                labels=True,
                toLocaleString=True
            )
        ).add_to(m)

        st.subheader(f"Mapa de {variavel_mapa} por Estado")
        components.html(m._repr_html_(), height=650)

    elif len(variaveis_selecionadas) > 1:
        st.warning("Selecione apenas **uma variável** para exibir o mapa.")
    else:
        st.info("Selecione uma variável para visualizar o mapa.")

    # Gráfico de série histórica
    if len(variaveis_selecionadas) == 1:
        variavel = variaveis_selecionadas[0]

        df_series = (
            df_filtrado.groupby(['Ano', 'Unidade da Federação'])[variavel]
            .sum()
            .reset_index()
        )
        colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22",
    "#17becf", "#393b79", "#637939", "#8c6d31", "#843c39", "#7b4173", "#3182bd", "#e6550d", "#31a354",
    "#756bb1", "#636363", "#6baed6", "#fd8d3c", "#74c476", "#9e9ac8", "#969696", "#a1d99b", "#fdae6b"]

        fig = px.line(
            df_series,
            x='Ano',
            y=variavel,
            color='Unidade da Federação',
            markers=True,
            title=f"Evolução de {variavel} ao longo dos anos por Estado",
            labels={'Ano': 'Ano', variavel: variavel},
            hover_data={
                'Ano': False,
                'Unidade da Federação': False,
                variavel: ':.0f'
            },
            color_discrete_sequence=colors
        )

        # Ajustes visuais
        fig.update_traces(
            hovertemplate=f"%{{y:,.0f}}<extra></extra>"
        )

        fig.update_layout(
            legend_title_text='Estados',
            hovermode='x unified',
            xaxis=dict(dtick=1),
            template='plotly_white',
            legend=dict(
                orientation="h",       
                yanchor="bottom",      
                y=-0.25,               
                xanchor="center",      
                x=0.5,                 
                title_text='',         
            )
        )

        st.plotly_chart(fig, use_container_width=True)

    elif len(variaveis_selecionadas) > 1:
        st.warning("Selecione apenas **uma variável** para visualizar a série histórica.")
    else:
        st.info("Selecione uma variável para visualizar a série histórica.")