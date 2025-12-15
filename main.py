# Iniciar uv na pasta do projeto
# uv add pandas (library) -> adiciona a library
# uv remove pytz (library) -> remove a library
# uv list (library) -> lista as libraries
# uv tree (library) -> lista as libraries e suas dependencias
# uv run main.py -> executa o arquivo

import requests
import pandas as pd
import time
from datetime import datetime, timedelta
from tqdm import tqdm  # barra de progresso

# Obtendo a lista de todas as criptomoedas
def get_usdt_pairs_mexc():
    url = 'https://api.mexc.com/api/v3/exchangeInfo'
    response = requests.get(url)
    response.raise_for_status()

    data = response.json()
    symbols = data.get('symbols', [])

    base_assets = set()
    trading_pairs = []

    for symbol_info in symbols:
        # status é "1" (string ou número) para pares ativos
        if str(symbol_info.get('status')) == '1' and symbol_info.get('quoteAsset') == 'USDT':
            base_assets.add(symbol_info['baseAsset'])
            trading_pairs.append(symbol_info['symbol'])

    return {
        'base_assets': sorted(base_assets),
        'trading_pairs': sorted(trading_pairs)
    }

# Lista com todas as criptomoedas disponíveis
usdt_data = get_usdt_pairs_mexc()
print("Total de criptomoedas base (USDT):", len(usdt_data['base_assets']))
print("Exemplos de criptos:", usdt_data['base_assets'][:10])
print("Total de pares com USDT:", len(usdt_data['trading_pairs']))
print("Exemplos de pares:", usdt_data['trading_pairs'][:10])

pairs_usdt = usdt_data['trading_pairs']

# Transformando a lista para o formato com hífen (ex: 'BTC-USD')
pairs_transformed = [pair.replace('USDT', '-USD') for pair in pairs_usdt]

print("\nExemplos de pares transformados:")
print(pairs_transformed[:10])


# Obtendo o preço histórico das cripmoedas
def get_kline_data(symbol, interval='1d', days=365):
    base_url = 'https://api.mexc.com/api/v3/klines'
    end_time = int(time.time() * 1000)
    start_time = int((datetime.now() - timedelta(days=days)).timestamp() * 1000)

    params = {
        'symbol': symbol,
        'interval': interval,
        'startTime': start_time,
        'endTime': end_time,
        'limit': 1000
    }

    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        data = response.json()

        df = pd.DataFrame(data, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_volume'
        ])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)
        df['close'] = pd.to_numeric(df['close'], errors='coerce')

        return df[['close']]

    except Exception as e:
        print(f"Erro ao baixar {symbol}: {e}")
        return None

# Obtendo o nome
def get_valid_symbols():
    url = "https://api.mexc.com/api/v3/exchangeInfo"
    response = requests.get(url)
    data = response.json()
    return [s['symbol'] for s in data['symbols']]

# Obtendo o preço histórico das cripmoedas e transformando em um dataframe
def build_price(pairs, limit=10):
    valid_symbols = get_valid_symbols()
    price_df = pd.DataFrame()

    for pair in tqdm(pairs[:limit]):
        if pair not in valid_symbols:
            print(f"Par inválido ou não disponível: {pair}")
            continue

        df = get_kline_data(pair)
        if df is not None and not df.empty:
            if df.shape[0] >= 300:
                df.rename(columns={'close': pair}, inplace=True)
                price_df = pd.concat([price_df, df[pair]], axis=1)

    return price_df

df_price = build_price(usdt_data['trading_pairs'], limit=5000)

list_pairs = get_valid_symbols()

# Localizando o Par BORGUSDT
print(list_pairs.index('BORGUSDT'))

# Salvando os dados de preço
df_price.to_csv('dados_precos_mexc.csv')

################## UTILIZANDO A COINGECKO ###############################
def get_cg_kline_data(coin_id, days=365, vs_currency='usd', max_retries=3):
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
    params = {
        'vs_currency': vs_currency,
        'days': days,
        'interval': 'daily'
    }

    for tentativa in range(max_retries):
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            prices = data.get('prices', [])

            if not prices:
                raise ValueError("Resposta sem preços.")

            df = pd.DataFrame(prices, columns=['timestamp', 'close'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')

            # ⬇️ Normaliza para 00:00:00
            df['timestamp'] = df['timestamp'].dt.normalize()
            df.set_index('timestamp', inplace=True)

            # Em caso de timestamps duplicados no mesmo dia, usa o último valor
            df = df[~df.index.duplicated(keep='last')]

            return df[['close']]

        except Exception:
            if tentativa < max_retries - 1:
                time.sleep(2.5)
            else:
                coins_com_erro.append(coin_id)
                return None


def build_price(coin_ids, limit=100, days=365):
    global coins_com_erro
    coins_com_erro = []

    price_df = pd.DataFrame()

    for coin_id in tqdm(coin_ids[:limit]):
        df = get_cg_kline_data(coin_id, days=days)

        if df is not None and not df.empty and df.shape[0] >= 300:
            df.rename(columns={'close': coin_id}, inplace=True)
            price_df = pd.concat([price_df, df[coin_id]], axis=1)

        time.sleep(2.3)  # Evita atingir o limite de 30/min

    if coins_com_erro:
        print(f"\n❌ Erros ao baixar {len(coins_com_erro)} criptos:")
        print(coins_com_erro[:20])  # Exibir só os 20 primeiros
    else:
        print("\n✅ Todos os dados foram baixados com sucesso!")

    return price_df

def get_all_coins_ids():
    url = "https://api.coingecko.com/api/v3/coins/list"
    response = requests.get(url)
    response.raise_for_status()
    data = response.json()
    return [coin['id'] for coin in data]

coin_ids = ['metis-token', 'jito-staked-sol', 'dogecoin']
coin_ids = ['swissborg', 'bitcoin', 'ethereum', 'solana', 'arbitrum', 'metis-token', 'jito-staked-sol', 'dogecoin']
df_prices_CG = build_price(coin_ids, limit=1000)
df_prices_CG.tail(10)

# Baixando os dados de todas as criptos
list_coins = get_all_coins_ids()
len(list_coins)
df_prices = build_price(list_coins, limit=100)

def buscar_id_por_nome(parte_do_nome):
    url = "https://api.coingecko.com/api/v3/coins/list"
    response = requests.get(url)
    data = response.json()
    return [coin for coin in data if parte_do_nome.lower() in coin['name'].lower()]

name_cripto = buscar_id_por_nome('metis')

# Obtendo o preço de todas as criptos
df_prices_CG = build_price(list_coins, limit=1000)


## Baixando e salvando por bloco ##
import os
from datetime import datetime

def build_price_em_blocos_csv(coin_ids, bloco_tamanho=100, dias=365, salvar_em='./dados_blocos'):
    global coins_com_erro
    os.makedirs(salvar_em, exist_ok=True)
    total_blocos = (len(coin_ids) + bloco_tamanho - 1) // bloco_tamanho
    data_str = datetime.now().strftime("%Y-%m-%d")

    for i in range(total_blocos):
        inicio = i * bloco_tamanho
        fim = min((i + 1) * bloco_tamanho, len(coin_ids))
        bloco = coin_ids[inicio:fim]

        print(f"\n🔄 Processando bloco {i + 1}/{total_blocos} ({fim - inicio} moedas)")

        coins_com_erro = []
        df_bloco = pd.DataFrame()

        for coin_id in tqdm(bloco):
            df = get_cg_kline_data(coin_id, days=dias)
            if df is not None and not df.empty and df.shape[0] >= 300:
                df.rename(columns={'close': coin_id}, inplace=True)
                df_bloco = pd.concat([df_bloco, df[coin_id]], axis=1)
            time.sleep(1.3)

        # Salvar bloco em CSV com data
        nome_arquivo = f'precos_bloco_{i + 1:02}_{data_str}.csv'
        caminho_saida = os.path.join(salvar_em, nome_arquivo)
        df_bloco.to_csv(caminho_saida)
        print(f"✅ Bloco {i + 1} salvo em {caminho_saida} ({df_bloco.shape[1]} moedas)")

        # Salvar erros também em CSV
        if coins_com_erro:
            erro_csv = os.path.join(salvar_em, f'erros_bloco_{i + 1:02}_{data_str}.csv')
            pd.DataFrame(coins_com_erro, columns=['coin_id']).to_csv(erro_csv, index=False)
            print(f"❌ {len(coins_com_erro)} moedas com erro salvas em {erro_csv}")

# Passo 1: Processar e salvar em blocos CSV
todos_os_ids = get_all_coins_ids()
build_price_em_blocos_csv(todos_os_ids[:400], bloco_tamanho=100)

# Função para juntar os blocos
def juntar_blocos_csv(pasta_dados='./dados_blocos', padrao='precos_bloco_'):
    arquivos_csv = sorted([f for f in os.listdir(pasta_dados) if f.startswith(padrao) and f.endswith('.csv')])
    df_total = pd.DataFrame()

    for arquivo in arquivos_csv:
        caminho = os.path.join(pasta_dados, arquivo)
        df_bloco = pd.read_csv(caminho, index_col=0, parse_dates=True)
        df_total = pd.concat([df_total, df_bloco], axis=1)

    print(f"🧩 Total de moedas unificadas: {df_total.shape[1]}")
    return df_total

# Passo 2: Juntar tudo em um único DataFrame
df_prices = juntar_blocos_csv()

# Buscando os dados OHLC
def get_ohlc_data_diario(coin_id, vs_currency='usd', days=365):
    """
    Obtém dados OHLC da CoinGecko e retorna candles diários com colunas nivel único.
    """
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/ohlc"
    params = {
        'vs_currency': vs_currency,
        'days': days
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if not data:
            print(f"Nenhum dado OHLC retornado para {coin_id}.")
            return None

        df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df['date'] = df['timestamp'].dt.date

        # Agrupar por dia e gerar novo DataFrame com colunas explícitas
        grouped = df.groupby('date').agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last'
        }).reset_index()

        df_final = pd.DataFrame({
            'date': pd.to_datetime(grouped['date']),
            'open': grouped['open'],
            'high': grouped['high'],
            'low': grouped['low'],
            'close': grouped['close']
        })

        df_final.set_index('date', inplace=True)
        return df_final

    except Exception as e:
        print(f"Erro ao obter OHLC diário para {coin_id}: {e}")
        return None

ticker = "bitcoin"
df_ohlc = get_ohlc_data_diario(ticker, days=365)


### Usando o OM-S&D ###
import numpy as np
# Calculando o Período da Volatilidade
vol_p1 = 20
df_prices["Vol"] = np.round(df_prices["swissborg"].rolling(vol_p1).std()*np.sqrt(252), 4)

# Filtrando e Organizando os Dados
df_prices["Date"] = df_prices.index
df_prices["WeekDay"] = df_prices["Date"].dt.dayofweek # segunda-feira (Monday) é dia 0
df_prices = df_prices.dropna(axis = 0)

# Calculando a Volatilidade Semanal
WeeklyVol = df_prices["Vol"]/np.sqrt(52)
RefPrice = df_prices["swissborg"]
df_prices["WeeklyVol"] = df_prices["Vol"]/np.sqrt(52)
df_prices["RefPrice"] = df_prices["swissborg"]

for i in range(1, len(df_prices)):
    if df_prices["WeekDay"][i] == 0:
        df_prices["WeeklyVol"][i] = WeeklyVol[i-1]
        df_prices["RefPrice"][i] = RefPrice[i-1]
    else:
        df_prices["WeeklyVol"][i] = df_prices["WeeklyVol"][i-1]
        df_prices["RefPrice"][i] = df_prices["RefPrice"][i-1]

# Calculando as Bandas Para a Próxima Semana
df_prices["Supply_Band_1d"] = np.round(df_prices["WeeklyVol"]*df_prices["RefPrice"] + df_prices["RefPrice"], 4)
df_prices["Demand_Band_1d"] = np.round(df_prices["RefPrice"] - df_prices["WeeklyVol"]*df_prices["RefPrice"], 4)
df_prices["Supply_Band_2d"] = np.round(2*df_prices["WeeklyVol"]*df_prices["RefPrice"] + df_prices["RefPrice"], 4)
df_prices["Demand_Band_2d"] = np.round(df_prices["RefPrice"] - 2*df_prices["WeeklyVol"]*df_prices["RefPrice"], 4)


from plotly.subplots import make_subplots
import plotly.graph_objects as go

# Semanal S&D Volatility Zones chart
fig = make_subplots(rows = 1, cols = 1,
                    shared_xaxes = True,
                    vertical_spacing = 0.1)

fig.add_trace(go.Scatter(x = df_prices.index, 
                            y = df_prices["swissborg"], 
                            name = "Price", 
                            line = dict(color = "black", width = 1)), 
                            row = 1, 
                            col = 1
    )
fig.add_trace(go.Scatter(x = df_prices.index, y = df_prices["Supply_Band_1d"]
                        , name = "Supply_Band_1d", line = dict(color = "Green", width = 1))
            , row = 1, col = 1)

fig.add_trace(go.Scatter(x = df_prices.index, y = df_prices["Demand_Band_1d"]
                        , name = "Demand_Band_1d", line = dict(color = "Red", width = 1))
            , row = 1, col = 1)

fig.add_trace(go.Scatter(x = df_prices.index, y = df_prices["Supply_Band_2d"]
                        , name = "Supply_Band_2d", line = dict(color = "Green", width = 1, dash = "dash"))
            , row = 1, col = 1)

fig.add_trace(go.Scatter(x = df_prices.index, y = df_prices["Demand_Band_2d"]
                        , name = "Demand_Band_2d", line = dict(color = "Red", width = 1, dash = "dash"))
            , row = 1, col = 1)

fig.update_layout(height = 800, width = 1000
                , title_text = "Weekly S&D Volatility Zones " + ticker + " OM_VOL"
                , font_color = "blue"
                , title_font_color = "black"
                , xaxis_title = "Years"
                , yaxis_title = "Close Price"
                , legend_title = "Indexes"
                , font = dict(size = 15, color = "Black")
                , xaxis_rangeslider_visible = False
                )
# fig.update_layout(hovermode = "x")

# Code to exclude empty dates from the chart
dt_all = pd.date_range(start = df_prices.index[0]
                    , end = df_prices.index[-1]
                    , freq = "D")
dt_all_py = [d.to_pydatetime() for d in dt_all]
dt_obs_py = [d.to_pydatetime() for d in df_prices.index]

dt_breaks = [d for d in dt_all_py if d not in dt_obs_py]

fig.update_xaxes(
    rangebreaks = [dict(values = dt_breaks)]
)

fig.show()

################################### UTILIZANDO O YFINANCE ###################################
import yfinance as yf

df = yf.download("BTC-USD", start="2025-01-01", end=None, interval="1d")
DF = yf.download("BORG-USD", "2024-01-01", "2025-08-01")

def get_crypto_prices(symbols, start="2023-01-01", end=None, interval="1d"):
    """
    Baixa preços históricos de criptomoedas e salva em um único DataFrame.

    Parameters:
        symbols (list): Lista de criptos no formato do Yahoo Finance (ex: 'BTC-USD').
        start (str): Data inicial no formato 'YYYY-MM-DD'.
        end (str): Data final no formato 'YYYY-MM-DD'. Se None, pega até hoje.
        interval (str): Intervalo dos dados ('1d', '1h', '1wk', etc.)

    Returns:
        pd.DataFrame: DataFrame com a data no índice e uma coluna para cada cripto.
    """
    if end is None:
        end = datetime.today().strftime("%Y-%m-%d")

    df_final = pd.DataFrame()

    for symbol in symbols:
        df = yf.download(symbol, start=start, end=end, interval=interval)
        if not df.empty:
            df = df[["Close"]]  # apenas o preço de fechamento
            df.rename(columns={"Close": symbol}, inplace=True)
            if df_final.empty:
                df_final = df
            else:
                df_final = df_final.join(df, how="outer")

    '''
    # Salva CSV com data no nome
    filename = f"crypto_prices_{datetime.today().strftime('%Y%m%d')}.csv"
    df_final.to_csv(filename)
    print(f"📁 Arquivo salvo: {filename}")
    '''

    return df_final

# Exemplo de uso:
pairs_transformed
# symbols_list = ["BTC-USD", "ETH-USD", "SOL-USD"]
df_prices = get_crypto_prices(pairs_transformed, start="2024-08-08")

# Usaremos get_level_values(1) para pegar o segundo nível (índice 1).
df = df_prices.copy() # É uma boa prática fazer uma cópia
df_prices.columns = df_prices.columns.get_level_values(1)
df_prices.columns.name = None # Limpa o nome do índice da coluna

# O método .dropna(axis=1) remove qualquer coluna que contenha valores nulos.
df_prices_cleaned = df_prices.dropna(axis=1)

# Alternativa 2:
# Mantém apenas colunas com pelo menos 300 linhas de dados válidos (não-NaN)
min_dias_validos = 300
df_filtrado_por_limite = df_prices.dropna(axis=1, thresh=min_dias_validos)


# Salvando o dataframe
# É uma boa prática salvar o DataFrame que foi limpo.
# Usaremos o df_filtrado_por_limite, que mantém criptos com um histórico mínimo.
filename = f"crypto_prices_{datetime.today().strftime('%Y%m%d')}.csv"
df_prices.to_csv(filename)
print(f"\n✅ DataFrame de preços salvo em: {filename}")

# Salvando o dataframe com xlsx
filename = f"crypto_prices_{datetime.today().strftime('%Y%m%d')}.xlsx"
df_prices.to_excel(filename)
print(f"\n✅ DataFrame de preços salvo em: {filename}")

# Setando o diretório atual
import os
print("Diretório atual de execução:", os.getcwd())

# Mudando o diretório de trabalho
import os
os.chdir('C:\\Users\\Thallys Geovany\\Meu Drive\\Python\\Pools\\my_pools')
print("Diretório atual de execução:", os.getcwd())

# Lendo o banco de dados
df_prices = pd.read_excel('crypto_prices_20250809.xlsx')

# O método .dropna(axis=1) remove qualquer coluna que contenha valores nulos.
df_prices_cleaned = df_prices.dropna(axis=1)

# Garanta que o índice seja DatetimeIndex e não uma coluna comum
df_prices_cleaned = df_prices_cleaned.set_index("Date")



'''
# Calcular retornos diários
returns = df_price.pct_change()

# Correlação entre os pares
correlation_matrix = returns.corr()

# Volatilidade de cada cripto (desvio padrão dos retornos)
volatility = returns.std()

# Exibir os mais voláteis
top_volatility = volatility.sort_values(ascending=True).head(10)
'''

# Remover autocorrelações (valores 1.0 na diagonal)
returns = df_prices_cleaned.pct_change()
correlation_matrix = returns.corr()
filtered_corr = correlation_matrix.copy()

for col in filtered_corr.columns:
    filtered_corr.loc[col, col] = None

# Manter apenas correlações maiores que 0.75
threshold = 0.5
strong_corr = filtered_corr.where(filtered_corr > threshold)

# Remover linhas e colunas totalmente vazias (sem nenhuma correlação forte)
strong_corr.dropna(how='all', axis=0, inplace=True)
strong_corr.dropna(how='all', axis=1, inplace=True)

# Resultado
strong_corr

# Remover pares duplicados
unique_pairs = set()
strong_pairs = []

for i in strong_corr.index:
    for j in strong_corr.columns:
        val = strong_corr.loc[i, j]
        if pd.notna(val):
            # Ordena os nomes para garantir unicidade
            pair = tuple(sorted([i, j]))
            if pair not in unique_pairs:
                unique_pairs.add(pair)
                strong_pairs.append((pair[0], pair[1], val))


# Converter em DataFrame
strong_pairs_df = pd.DataFrame(strong_pairs, columns=['Crypto1', 'Crypto2', 'Correlation'])

# Ordenar por correlação descendente
strong_pairs_df.sort_values(by='Correlation', ascending=False, inplace=True)

# Adicionar volatilidade dos dois criptoativos ao DataFrame de pares
returns = df_prices_cleaned.pct_change()
volatility = returns.std()  # Series: índice = nome do par, valor = volatilidade

strong_pairs_df['Vol_Crypto1'] = strong_pairs_df['Crypto1'].map(volatility)
strong_pairs_df['Vol_Crypto2'] = strong_pairs_df['Crypto2'].map(volatility)

# Calcular a diferença absoluta de volatilidade (ou outra métrica relativa, como a razão)
strong_pairs_df['Volatility_Diff'] = (strong_pairs_df['Vol_Crypto1'] - strong_pairs_df['Vol_Crypto2']).abs()

# (Opcional) Métrica alternativa: razão entre as volatilities (mais sensível)
# strong_pairs_df['Volatility_Ratio'] = strong_pairs_df[['Vol_Crypto1', 'Vol_Crypto2']].max(axis=1) / strong_pairs_df[['Vol_Crypto1', 'Vol_Crypto2']].min(axis=1)

# Ordenar pelos pares mais correlacionados e mais estáveis (volatilidade semelhante)
filtered_df = strong_pairs_df.sort_values(by=['Correlation', 'Volatility_Diff'], ascending=[False, True])
filtered_df.head(20)

# Ordenar pela Volatility_Diff
filtered_df = strong_pairs_df.sort_values(by=['Volatility_Diff'], ascending=[True])
filtered_df.head(20)

# Filtrando os dados com BTCUSDT presente na coluna Crypto1 ou Crypto2
df_cripto = filtered_df[(filtered_df['Crypto2'] == 'BORG-USD')]
df_cripto = filtered_df[(filtered_df['Crypto1'] == 'ETH-USD') | (filtered_df['Crypto2'] == 'ETH-USD')]
df_cripto.head(30)


df_cripto = filtered_df[(filtered_df['BORGUSDT'] == 'BTCUSDT') | (filtered_df['BORGUSDT'] == 'SOLUSDT')]
df_cripto = filtered_df[(filtered_df['Crypto1'] == 'BORGUSDT') | (filtered_df['Crypto2'] == 'BORGUSDT')]



df_cripto.head(10)



# Obtendo a data mais antiga de um par
def get_oldest_kline_date(symbol: str, interval='1d'):
    url = 'https://api.mexc.com/api/v3/klines'
    start_time = int(datetime(2023, 1, 1).timestamp() * 1000)  # 01-01-2023 em ms

    params = {
        'symbol': symbol,
        'interval': interval,
        'startTime': start_time
    }

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        if data:
            open_time_ms = data[0][0]
            open_time = datetime.utcfromtimestamp(open_time_ms / 1000)
            return open_time
        else:
            print(f"Nenhum dado retornado para {symbol} a partir de 01-01-2023.")
            return None
    except Exception as e:
        print(f"Erro ao obter dados para {symbol}: {e}")
        return None

print(get_oldest_kline_date('ETHUSDT'))
