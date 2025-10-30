# backend_ia.py
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
import pandas as pd
#from dotenv import load_dotenv
import os
import streamlit as st

#load_dotenv()

def gerar_analise_ia(df_filtrado: pd.DataFrame, variavel: str) -> str:
    """
    Gera uma análise textual baseada exclusivamente nos dados filtrados.
    Inclui informações detalhadas sobre os filtros aplicados (estados, produtos, anos e variável).
    """

    if df_filtrado.empty:
        return "⚠️ Não há dados disponíveis para os filtros aplicados."

    # 🧩 Identificar filtros aplicados
    estados = ", ".join(sorted(df_filtrado['Unidade da Federação'].unique()))
    produtos = ", ".join(sorted(df_filtrado['Produto das lavouras temporárias e permanentes'].unique()))
    anos_inicio = int(df_filtrado['Ano'].min())
    anos_fim = int(df_filtrado['Ano'].max())
    anos = f"{anos_inicio} a {anos_fim}"

    # 📊 Criar resumo por estado e ano
    resumo = (
        df_filtrado.groupby(['Ano', 'Unidade da Federação'])[variavel]
        .sum()
        .reset_index()
        .sort_values(by=['Unidade da Federação', 'Ano'])
        .to_string(index=False)
    )

    # 🧠 Prompt detalhado e direcionado
    template = """
    Você é um analista de dados do IBGE especializado em agricultura brasileira.
    Analise APENAS os dados e filtros a seguir — não mencione estados, produtos ou anos que não estejam listados.

    **Filtros aplicados pelo usuário:**
    - Período analisado: {anos}
    - Estados selecionados: {estados}
    - Produto(s) analisado(s): {produtos}
    - Variável selecionada: {variavel}

    **Dados filtrados (valores da variável por Estado e Ano):**
    {resumo}

    **Instruções para sua análise:**
    1. Faça uma leitura detalhada dos dados apresentados;
    2. Descreva a tendência ao longo do tempo (crescimento, queda ou estabilidade);
    3. Destaque diferenças entre os estados listados;
    4. Aponte os estados com melhor e pior desempenho dentro do período;
    5. Se possível, mencione causas prováveis (clima, políticas, produtividade, infraestrutura etc.);
    6. Conclua com um resumo geral, **baseado somente nos filtros e dados acima**.

    Gere um texto analítico, técnico e claro, no estilo de relatório do IBGE.
    """

    prompt = PromptTemplate(
        input_variables=["anos", "estados", "produtos", "variavel", "resumo"],
        template=template
    )

    prompt_text = prompt.format(
        anos=anos,
        estados=estados,
        produtos=produtos,
        variavel=variavel,
        resumo=resumo
    )

    # 🔮 Modelo OpenAI configurado
    llm = ChatOpenAI(
        model_name="gpt-3.5-turbo",
        temperature=0.4,
        max_tokens=1200,
        api_key=st.secrets["openai"]["OPENAI_API_KEY"]

    )

    resposta = llm.invoke(prompt_text)
    return resposta.content
