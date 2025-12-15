
import requests
import pandas as pd
from supabase import create_client
from dotenv import load_dotenv
import os
import numpy as np
import re

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_API_KEY")

supabase = create_client(url, key)

# Ler tabela supabase
data = supabase.table("tokens_info").select("*").execute()

# Transformar em DataFrame
df_tokens = pd.DataFrame(data.data)

# Selecionando os 500 primeiros
df_tokens = df_tokens.head(500)

# Lista de networks para obter os dados das pools
networks_list = ['ethereum', 'solana', 'binance-smart-chain', 'polygon-pos', 'arbitrum-one', 'base', 'optimistic-ethereum']

# Filtrar apenas contratos na rede Ethereum
network = networks_list[0] # Precisamos de um loop para todas as networks
df_tokens["platforms"] = df_tokens["platforms"].apply(
    lambda x: {network: x.get(network)} if isinstance(x, dict) and x.get(network) else {}
)

# Matendo apenas os tokens que possuem contrato na rede Ethereum
df_tokens = df_tokens[df_tokens["platforms"].apply(lambda x: isinstance(x, dict) and network in x)]

# Obtendo o endereço do contrato do primeiro token como exemplo
contract_address = df_tokens.iloc[0]["platforms"][network]
token = contract_address

network_by_id = {
    'ethereum': 'eth',
    'solana': 'solana',
    'binance-smart-chain': 'bsc',
    'polygon-pos': 'polygon_pos',
    'arbitrum-one': 'arbitrum',
    'base': 'base',
    'optimistic-ethereum': 'optimism',
}

# Localizar o ID da network pelo nome
network_id = network_by_id.get(network, None)

# Lista de dex disponíveis
# dex = ['uniswap_v3', 'uniswap-v4-ethereum', 'curve', 'fluid-ethereum']

'''
network_id = 'arbitrum'
network_id = 'bsc'
network_id = 'eth'
network_id = 'polygon_pos'
network_id = 'solana'
network_id = 'base'
network_id = 'optimism'

token = '0x0c880f6761F1af8d9Aa9C466984b80DAb9a8c9e8' # Pendle / Arbitrum
token = '0xdac17f958d2ee523a2206206994597c13d831ec7' # Tether
token = '0xc3c7d422809852031b44ab29eec9f1eff2a58756' # Ldao
token = '0x5A98FcBEA516Cf06857215779Fd812CA3beF1B32' # Ldao
token = '0x13Ad51ed4F1B7e9Dc168d8a00cB3f4dDD85EfA60' # Ldao / Arbitrum
token = '0xf97f4df75117a78c1A5a0DBb814Af92458539FB4' # Link / Arbitrum
token = '0x514910771AF9Ca656af840dff83E8264EcF986CA' # Link / Ethereum
'''

pools = requests.get(
    f"https://api.geckoterminal.com/api/v2/networks/{network_id}/tokens/{token}/pools",
    timeout=20,
).json()['data']

# Total de pools que envolvem esse token
len(pools)

'''
# Dados das pools
pool_addr = pools[0]['attributes']['address']
pool_name = pools[0]['attributes']['name']
price_percentage = pools[0]['attributes']['price_change_percentage']['h24']
dex = pools[0]['relationships']['dex']['data']['id']
'''

# Obtendo uma pool específica
pool = pools[1] # Precisa de um loop para analisar todas as pools

# Dados das pools
pool_addr = pool['attributes']['address']
pool_name = pool['attributes']['name']
vol_24h = pool['attributes']['volume_usd']['h24']
reserve_usd = pool['attributes']['reserve_in_usd']
token_price_usd = pool['attributes']['token_price_usd']
price_percentage = pool['attributes']['price_change_percentage']['h24']
dex = pool['relationships']['dex']['data']['id']

def extract_fee(name: str):
    match = re.search(r"(\d+\.?\d*)%", name)
    if match:
        return float(match.group(1)) / 100
    return None

def extract_tokens_from_pool_name(name: str):
    """
    Extrai token A, token B e fee (se existir) do nome do pool.
    Exemplos:
        "PENDLE / WETH 0.05%" → ("PENDLE", "WETH", "0.05%")
        "USDC / USDT" → ("USDC", "USDT", None)
    """

    # 1) Primeiro extrair a fee, se existir
    fee_pattern = r"(\d+\.?\d*%)$"
    fee_match = re.search(fee_pattern, name.strip())
    fee = fee_match.group(1) if fee_match else None

    # 2) Remover a fee para extrair apenas os tokens
    name_without_fee = re.sub(fee_pattern, "", name).strip()

    # 3) Separar pelo " / "
    if " / " in name_without_fee:
        token_a, token_b = name_without_fee.split(" / ", maxsplit=1)
        return token_a.strip(), token_b.strip(), fee

    # 4) Caso inesperado, retorna None
    return None, None, fee

def calc_fee_apr(vol_24h, reserve, fee):
    # Se fee ou volume 24h ou reserve for None ou reserve for 0, retorna None
    if fee is None or vol_24h is None or reserve is None or reserve == 0:
        return None
    # Calcula o APR baseado na fee e volume 24h
    apr = (vol_24h * fee) / reserve * 365
    return apr

# Extraindo tokens e fee do nome da pool
token_a, token_b, fee = extract_tokens_from_pool_name(pool_name)

# Calculando o APR baseado na fee e volume 24h
apr_h24 = calc_fee_apr(vol_24h, reserve_usd, fee)

# Armazenar os dados em um DataFrame
df_pool = pd.DataFrame([{
    "pool": pool_name,
    "token_a": token_a,
    "token_b": token_b,
    "fee": fee,
    "token_price_usd": token_price_usd,
    "vol_24h": vol_24h,
    "reserve_usd": reserve_usd,
    "apr_h24": apr_h24,
    "price_percentage": price_percentage,
    "dex": dex,
    "pool_addr": pool_addr,
}])




# Base URL
'https://api.geckoterminal.com/api/v2'

'''
# Listando as networks disponíveis
networks = requests.get(
    f"https://api.geckoterminal.com/api/v2/networks",
     timeout=20).json()['data']

# Total de networks disponíveis
len(networks)

networks_id = [item["id"] for item in networks]
networks_name = [item["attributes"]["id"] for item in networks]
'''




# Obtendo os dados OHLCV da pool
resp = requests.get(
    f"https://api.geckoterminal.com/api/v2/networks/{network}/pools/{pool_addr}/ohlcv/minute",
    params={"aggregate": 15, "limit": 1000}).json()

df = pd.DataFrame(resp['data']['attributes']['ohlcv_list'],
                  columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

df.set_index('timestamp', inplace=True)
df.index = pd.to_datetime(df.index, unit='s')

df.head()


import requests
import time

# Base URL
'https://pro-api.coingecko.com/api/v3/'

def get_contracts_df():
    """Retorna DataFrame com id, symbol, name e contratos (platforms)."""
    url = "https://api.coingecko.com/api/v3/coins/list?include_platform=true"
    response = requests.get(url)
    response.raise_for_status()
    data = response.json()
    tokens = [
        {
            "id": token["id"],
            "symbol": token["symbol"],
            "name": token["name"],
            "platforms": token.get("platforms", {})
        }
        for token in data
    ]
    return pd.DataFrame(tokens)

# Dataframe com todos os tokens e contratos
df = get_contracts_df()
df = df[3:19407]

# Eliminar tokens sem contratos
df1 = df[df["platforms"].map(bool)]

# Pesquisar um token pelo nome ou símbolo
search_term = "solana"
filtered_df = df1[
    df1["name"].str.contains(search_term, case=False) |
    df1["symbol"].str.contains(search_term, case=False)
]
filtered_df[80:100]

# Salvar os contratos em Excel
df1.to_csv("Top_contracts.csv", index=False)


def get_market_data(limit=500, delay=20):
    """Retorna DataFrame com dados de marketcap, supply, etc."""
    all_data = []
    per_page = 250
    pages = (limit // per_page) + (1 if limit % per_page else 0)

    for page in range(1, pages + 1):
        url = "https://api.coingecko.com/api/v3/coins/markets"
        params = {
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": per_page,
            "page": page
        }
        response = requests.get(url, params=params)
        if response.status_code == 429:
            print("⚠️ Rate limit atingido. Aguardando 60 segundos...")
            time.sleep(60)
            continue  # tenta novamente
        response.raise_for_status()
        all_data.extend(response.json())
        print(f"✅ Página {page} de {pages} carregada.")

        # espera entre páginas
        time.sleep(delay)

    # Criar DataFrame apenas com as colunas relevantes
    df_market = pd.DataFrame(all_data)[[
        "id", "symbol", "name", "current_price", "market_cap",
        "market_cap_rank", 'fully_diluted_valuation', "total_volume", "total_supply",
        "circulating_supply", 'total_supply', 'max_supply'
    ]]

    return df_market


df_market = get_market_data(limit=20000)


def merge_token_info(df_market, df_tokens):
    # Faz o merge apenas dos tokens que aparecem em ambos os dataframes
    df_merged = pd.merge(
        df_market,
        df_tokens[["id", "symbol", "name", "platforms"]],
        on=["id", "symbol", "name"],
        how="left"
    )
    # Normaliza a coluna 'platforms' para garantir dicionário
    df_merged["platforms"] = df_merged["platforms"].apply(
        lambda x: x if isinstance(x, dict) else {}
    )

    # Adiciona coluna 'is_native'
    # True se não houver contratos em nenhuma plataforma
    df_merged["has_contract"] = df_merged["platforms"].apply(
        lambda x: isinstance(x, dict) and any(v not in [None, ""] for v in x.values())
    )

    return df_merged

df_tokens = merge_token_info(df_market, df1)

# Remover colunas duplicadas
df_tokens = df_tokens.loc[:, ~df_tokens.columns.duplicated()]

# Renomear 'id' → 'id_coin' (para evitar conflito com chave primária do Supabase)
if 'id' in df_tokens.columns:
    df_tokens.rename(columns={'id': 'id_coin'}, inplace=True)

# Converter explicitamente apenas colunas numéricas
for col in df_tokens.select_dtypes(include=['float', 'int']).columns:
    df_tokens[col] = df_tokens[col].replace({np.nan: None})

if "market_cap_rank" in df_tokens.columns:
    df_tokens["market_cap_rank"] = (
        pd.to_numeric(df_tokens["market_cap_rank"], errors="coerce")
        .fillna(0)
        .astype(int)
    )

# Salvar os tokens em Excel
df_tokens.to_csv("Tokens_info.csv", index=False)


from supabase import create_client
from dotenv import load_dotenv
import os
import numpy as np

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_API_KEY")

supabase = create_client(url, key)

# Converter o DataFrame em uma lista de dicionários
records = df_tokens.to_dict(orient="records")

# Inserir na tabela 'tokens_info' (por exemplo)
batch_size = 500
for i in range(0, len(records), batch_size):
    batch = records[i:i + batch_size]
    supabase.table("tokens_info").upsert(batch, on_conflict="id").execute()

print("✅ Upload concluído com sucesso!")



df_tokens[20:40]

# Filtrando as linhas em que a coluna 'platforms' tem valores NaN
df_nan = df_tokens[df_tokens["platforms"].isna()]


df_tokens3 = df_tokens[df_tokens["platforms"].map(bool)]


# Ordenando pela coluna market_cap
df_tokens = df_tokens.sort_values(by="market_cap", ascending=False)

# Pesquisar um token pelo nome ou símbolo
search_term = "btc"
filtered_df = df_tokens[
    df_tokens["name"].str.contains(search_term, case=False) |
    df_tokens["symbol"].str.contains(search_term, case=False)
]


def get_top_tokens(limit=10):
    """Obtém os tokens por market cap (máx. 250 por página)."""
    tokens = []
    per_page = 250
    pages = (limit // per_page) + (1 if limit % per_page else 0)

    for page in range(1, pages + 1):
        url = "https://api.coingecko.com/api/v3/coins/markets"
        params = {
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": per_page,
            "page": page
        }
        response = requests.get(url, params=params)
        response.raise_for_status()
        tokens.extend(response.json())
        time.sleep(2)  # evita limite de requisições
    return tokens[:limit]


top_tokens = get_top_tokens(limit=100)


def get_contracts(coin_id):
    """Busca os endereços de contrato de um token específico."""
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}"
    response = requests.get(url)
    response.raise_for_status()
    data = response.json()

    # Dicionário com as chains e contratos disponíveis
    platforms = data.get("detail_platforms", {})
    contracts = {
        chain: info.get("contract_address")
        for chain, info in platforms.items()
        if info.get("contract_address")
    }
    return contracts

token = top_tokens[1]

coin_id = token["id"]
name = token["name"]
symbol = token["symbol"]

try:
    contracts = get_contracts(symbol)
except Exception as e:
    contracts = {}


def main():
    top_tokens = get_top_tokens(limit=10)
    results = []

    for token in top_tokens:
        coin_id = token["id"]
        name = token["name"]
        symbol = token["symbol"]
        try:
            contracts = get_contracts(coin_id)
        except Exception as e:
            contracts = {}
        results.append({
            "id": coin_id,
            "name": name,
            "symbol": symbol,
            "contracts": contracts
        })
        print(f"✅ {name}: {contracts}")
        time.sleep(1.2)  # para evitar bloqueio da API

    # Exemplo: salvar em CSV
    import pandas as pd
    df = pd.DataFrame(results)
    # df.to_csv("top500_contracts.csv", index=False)
    # print("\nArquivo salvo: top500_contracts.csv")


if __name__ == "__main__":
    main()




