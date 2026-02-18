import streamlit as st
import pandas as pd
import plotly.express as px

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Dashboard XCAR Pro", layout="wide", initial_sidebar_state="expanded")

# Estilo Customizado (CSS para deixar bonito)
st.markdown("""
<style>
    [data-testid="stMetricValue"] {
        font-size: 24px;
    }
    h3 {
        padding-top: 1rem;
        padding-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

st.title("🚀 Dashboard XCAR - Performance Pro")
st.markdown("---")

# --- CARREGAMENTO DO ARQUIVO ---
uploaded_file = st.file_uploader("📂 Arraste seu arquivo 'RELATÓRIO-GERAL-ADS-XCAR.csv' aqui", type=['csv', 'xlsx'])

if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file)
    except UnicodeDecodeError:
        df = pd.read_csv(uploaded_file, encoding='latin1')

    # --- LIMPEZA E TRATAMENTO ---
    df = df.dropna(subset=['Nome da campanha'])
    
    # Tratamento de Nulos
    cols_numericas = ['Valor usado (BRL)', 'Conversas por mensagem iniciadas', 'Impressões', 'Alcance', 'Frequência']
    for col in cols_numericas:
        if col in df.columns:
            df[col] = df[col].fillna(0)

    # Converter Data
    if 'Dia' in df.columns:
        df['Dia'] = pd.to_datetime(df['Dia'])
        df['Dia da Semana'] = df['Dia'].dt.day_name()
        # Traduzir dias
        dias_traducao = {
            'Monday': 'Segunda', 'Tuesday': 'Terça', 'Wednesday': 'Quarta', 
            'Thursday': 'Quinta', 'Friday': 'Sexta', 'Saturday': 'Sábado', 'Sunday': 'Domingo'
        }
        df['Dia da Semana'] = df['Dia da Semana'].map(dias_traducao)

    # --- BARRA LATERAL (FILTROS) ---
    st.sidebar.header("🎯 Filtros")
    
    min_date = df['Dia'].min()
    max_date = df['Dia'].max()
    date_range = st.sidebar.date_input("Período", [min_date, max_date])
    
    campanhas = df['Nome da campanha'].unique()
    sel_campanhas = st.sidebar.multiselect("Campanhas", campanhas, default=campanhas)

    # Aplicar Filtros
    mask = (df['Dia'].dt.date >= date_range[0]) & (df['Dia'].dt.date <= date_range[1]) & (df['Nome da campanha'].isin(sel_campanhas))
    df_filtered = df.loc[mask]

    if df_filtered.empty:
        st.warning("Nenhum dado encontrado para esse filtro.")
        st.stop()

    # --- CÁLCULOS GERAIS ---
    investimento = df_filtered['Valor usado (BRL)'].sum()
    mensagens = df_filtered['Conversas por mensagem iniciadas'].sum()
    impressoes = df_filtered['Impressões'].sum()
    alcance = df_filtered['Alcance'].sum() # Soma bruta pode duplicar alcance, mas serve de norte
    
    cpa = investimento / mensagens if mensagens > 0 else 0
    cpm = (investimento / impressoes) * 1000 if impressoes > 0 else 0
    frequencia_media = impressoes / alcance if alcance > 0 else 0

    # --- ABAS DE NAVEGAÇÃO ---
    tab1, tab2, tab3 = st.tabs(["📊 Visão Geral", "👥 Públicos & Dias", "🎨 Criativos (Anúncios)"])

    # === ABA 1: VISÃO GERAL ===
    with tab1:
        # Cards de KPIs
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("💰 Investimento", f"R$ {investimento:,.2f}")
        col2.metric("📩 Mensagens", int(mensagens))
        col3.metric("📉 Custo p/ Msg", f"R$ {cpa:,.2f}", delta_color="inverse")
        col4.metric("👁️ CPM (Custo/Mil)", f"R$ {cpm:,.2f}")
        col5.metric("🔄 Frequência", f"{frequencia_media:.2f}x")

        st.markdown("### 📈 Evolução no Tempo")
        df_daily = df_filtered.groupby('Dia')[['Conversas por mensagem iniciadas', 'Valor usado (BRL)']].sum().reset_index()
        
        # Gráfico Combinado (Linha e Barra)
        fig = px.line(df_daily, x='Dia', y='Conversas por mensagem iniciadas', title="Mensagens vs. Investimento", markers=True)
        fig.add_bar(x=df_daily['Dia'], y=df_daily['Valor usado (BRL)'], name="Investimento (R$)", opacity=0.3)
        fig.update_layout(yaxis_title="Qtd Mensagens", hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True)

    # === ABA 2: PÚBLICOS & DIAS ===
    with tab2:
        col_pub1, col_pub2 = st.columns(2)
        
        with col_pub1:
            st.markdown("### 🎯 Top Conjuntos de Anúncios (Públicos)")
            df_adset = df_filtered.groupby('Nome do conjunto de anúncios')[['Conversas por mensagem iniciadas', 'Valor usado (BRL)']].sum().reset_index()
            df_adset['CPA'] = df_adset['Valor usado (BRL)'] / df_adset['Conversas por mensagem iniciadas']
            df_adset = df_adset.sort_values('Conversas por mensagem iniciadas', ascending=True).tail(10)
            
            fig_adset = px.bar(df_adset, x='Conversas por mensagem iniciadas', y='Nome do conjunto de anúncios', orientation='h', text_auto=True, color='Conversas por mensagem iniciadas')
            st.plotly_chart(fig_adset, use_container_width=True)

        with col_pub2:
            st.markdown("### 📆 Melhores Dias da Semana")
            # Ordenar dias corretamente
            ordem_dias = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']
            df_week = df_filtered.groupby('Dia da Semana')['Conversas por mensagem iniciadas'].sum().reindex(ordem_dias).reset_index()
            
            fig_week = px.bar(df_week, x='Dia da Semana', y='Conversas por mensagem iniciadas', color='Dia da Semana')
            st.plotly_chart(fig_week, use_container_width=True)

        st.markdown("---")
        st.markdown("### 🚻 Idade e Gênero")
        if 'Idade' in df_filtered.columns and 'Gênero' in df_filtered.columns:
            df_demo = df_filtered.groupby(['Idade', 'Gênero'])['Conversas por mensagem iniciadas'].sum().reset_index()
            fig_demo = px.bar(df_demo, x='Idade', y='Conversas por mensagem iniciadas', color='Gênero', barmode='group')
            st.plotly_chart(fig_demo, use_container_width=True)

    # === ABA 3: CRIATIVOS ===
    with tab3:
        st.markdown("### 🏆 Ranking de Criativos")
        st.caption("Ordene a tabela clicando no título das colunas.")
        
        df_ads = df_filtered.groupby('Nome do anúncio').agg({
            'Conversas por mensagem iniciadas': 'sum',
            'Valor usado (BRL)': 'sum',
            'Impressões': 'sum',
            'Alcance': 'sum'
        }).reset_index()

        df_ads['CPA (R$)'] = df_ads['Valor usado (BRL)'] / df_ads['Conversas por mensagem iniciadas']
        df_ads['CPM (R$)'] = (df_ads['Valor usado (BRL)'] / df_ads['Impressões']) * 1000
        
        # Filtrar apenas anúncios que gastaram algo para não poluir
        df_ads = df_ads[df_ads['Valor usado (BRL)'] > 0].sort_values('Conversas por mensagem iniciadas', ascending=False)

        # Exibir Tabela Formatada
        st.dataframe(
            df_ads.style.format({
                'Valor usado (BRL)': 'R$ {:.2f}',
                'CPA (R$)': 'R$ {:.2f}',
                'CPM (R$)': 'R$ {:.2f}',
                'Impressões': '{:,.0f}',
                'Alcance': '{:,.0f}'
            }).background_gradient(subset=['Conversas por mensagem iniciadas'], cmap='Greens'),
            use_container_width=True,
            height=500
        )

else:
    st.info("👆 Faça o upload do arquivo CSV para começar.")