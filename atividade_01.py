import pandas as pd
import polars as pl
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
import os
import traceback

pl.Config.set_fmt_float("full")

ENDERECO_DADOS = r'./../dados/'

ARQUIVOS_CSV_ORIGINAIS = [
    ENDERECO_DADOS + '202301_AuxilioBrasil.csv',
    ENDERECO_DADOS + '202302_AuxilioBrasil.csv',
]

def garantir_utf8(caminho_original, encoding_origem='latin-1'):
    caminho_utf8 = caminho_original.replace('.csv', '_utf8.csv')
    if not os.path.exists(caminho_utf8):
        print(f'Convertendo {caminho_original} para UTF-8...')
        with open(caminho_original, 'r', encoding=encoding_origem, errors='replace') as f_in, \
             open(caminho_utf8, 'w', encoding='utf-8') as f_out:
            for linha in f_in:
                f_out.write(linha)
    return caminho_utf8

ARQUIVOS_CSV = [garantir_utf8(caminho) for caminho in ARQUIVOS_CSV_ORIGINAIS]

try:
    print('Lendo arquivos CSV')
    inicio = datetime.now()

    df_plano_execucao = (
        pl.scan_csv(
            ARQUIVOS_CSV,
            separator=';',
            encoding='utf8',
        )
        .select(['NOME MUNICÍPIO', 'VALOR PARCELA'])
        .with_columns([
            pl.col('NOME MUNICÍPIO').cast(pl.Categorical),
            pl.col('VALOR PARCELA')
                .str.replace_all('.', '', literal=True)
                .str.replace(',', '.', literal=True)
                .cast(pl.Float64, strict=False),
        ])
        .group_by('NOME MUNICÍPIO')
        .agg(pl.col('VALOR PARCELA').sum())
        .sort('VALOR PARCELA', descending=True)
    )

    print('\nPlano de Execução')
    print(df_plano_execucao.explain())

    df_bolsa_familia = df_plano_execucao.collect()
    print(df_bolsa_familia.head(10))

    final = datetime.now()
    print(f'Tempo de execução {final - inicio}')

    os.makedirs(ENDERECO_DADOS, exist_ok=True)

    print('\nIniciando a Gravação do Arquivo Parquet...')
    caminho_saida = os.path.join(ENDERECO_DADOS, 'Auxilio_brasil.parquet')
    df_bolsa_familia.write_parquet(caminho_saida)

    print(f'\nArquivo Parquet salvo com sucesso em: {os.path.abspath(caminho_saida)}')
    final = datetime.now()
    print(f'\nTotal do tempo gasto {final - inicio}')

except Exception as e:
    print(f'Erro ao ler arquivos CSV: {e}')
    traceback.print_exc()