import requests
import pandas as pd
from supabase import create_client
from dotenv import load_dotenv
import os
import time
import re
import math

# -----------------------------
# Funções auxiliares
# -----------------------------

def extract_fee(name: str):
    match = re.search(r"(\d+\.?\d*)%", name)
    if match:
        return float(match.group(1)) / 100
    return None


def extract_tokens_from_pool_name(name: str):
    fee_pattern = r"(\d+\.?\d*%)$"
    fee_match = re.search(fee_pattern, name.strip())
    fee = fee_match.group(1) if fee_match else None

    name_without_fee = re.sub(fee_pattern, "", name).strip()

    if " / " in name_without_fee:
        token_a, token_b = name_without_fee.split(" / ", maxsplit=1)
        return token_a.strip(), token_b.strip(), fee

    return None, None, fee


def calc_fee_apr(vol_24h, reserve_usd, fee_str):
    """Calcula APR com verificação de tipos e conversões."""
    
    # Se não houver fee, retorna None
    if not fee_str or "%" not in str(fee_str):
        return None
    
    try:
        fee = float(fee_str.replace("%", "")) / 100
        vol_24h = float(vol_24h)
        reserve_usd = float(reserve_usd)
    except ValueError:
        return None
    
    if reserve_usd == 0:
        return None
    
    return (vol_24h * fee) / reserve_usd * 365

# -----------------------------
# Configurações iniciais
# -----------------------------

# Rede → ID GeckoTerminal
network_by_id = {
    'ethereum': 'eth',
    'solana': 'solana',
    'binance-smart-chain': 'bsc',
    'polygon-pos': 'polygon_pos',
    'arbitrum-one': 'arbitrum',
    'base': 'base',
    'optimistic-ethereum': 'optimism',
}

networks_list = [
    'arbitrum-one', 'solana', 'ethereum', 'binance-smart-chain',
    'polygon-pos', 'base', 'optimistic-ethereum'
]

# -----------------------------
# Ler tokens do Supabase
# -----------------------------
load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_API_KEY")

supabase = create_client(url, key)

data = supabase.table("tokens_info").select("*").execute()
df_tokens = pd.DataFrame(data.data)

# Pegamos apenas os 500 primeiros
df_tokens = df_tokens.head(300)

# -----------------------------
# DataFrame final com pools
# -----------------------------

all_pools_data = []

# ==========================================================
# LOOP PRINCIPAL → redes → tokens → pools
# ==========================================================

for network in networks_list[0:2]: # Loop somente nas 2 primeiras redes para teste

    print(f"\n🔍 Processando rede: {network}")

    # Selecionar SOMENTE tokens com contrato nessa rede
    df_filtered = df_tokens.copy()

    df_filtered["platforms"] = df_filtered["platforms"].apply(
        lambda x: {network: x.get(network)} if isinstance(x, dict) and x.get(network) else {}
    )

    df_filtered = df_filtered[df_filtered["platforms"].apply(lambda x: network in x)]

    # Se nenhum token tiver contrato nessa rede, pula
    if df_filtered.empty:
        print(f"⚠️ Nenhum token com contrato na rede {network}. Pulando...")
        continue

    # ID da rede para a API GeckoTerminal
    network_id = network_by_id.get(network)

    # Loop por cada token com contrato nessa rede
    for idx, row in df_filtered.head(200).iterrows(): # Loop somente nos 200 primeiros tokens para teste

        contract_address = row["platforms"][network]
        token_id = contract_address  # GeckoTerminal usa o contrato como ID

        print(f"  → Token: {row['symbol']} | contrato: {contract_address}")

        # Chamada para obter pools
        url = f"https://api.geckoterminal.com/api/v2/networks/{network_id}/tokens/{token_id}/pools"

        try:
            response = requests.get(url, timeout=20)
            response.raise_for_status()

            pools = response.json().get("data", [])

        except Exception as e:
            print(f"    ❌ Erro ao obter pools: {e}")
            continue

        print(f"    ✓ Total de pools encontradas: {len(pools)}")

        # Loop sobre cada pool desse token
        for pool in pools:

            attrs = pool["attributes"]
            rel = pool["relationships"]

            pool_name = attrs.get("name")
            vol_24h = float(pool['attributes']['volume_usd']['h24'])
            reserve_usd = float(pool['attributes']['reserve_in_usd'])
            token_price_usd = float(pool['attributes']['token_price_usd'])
            price_percentage = attrs["price_change_percentage"].get("h24")
            dex = rel["dex"]["data"]["id"]
            pool_addr = attrs["address"]

            # Extração nome → tokens e fee
            token_a, token_b, fee_str = extract_tokens_from_pool_name(pool_name)

            fee = None
            if fee_str:
                fee = float(fee_str.replace("%", "")) / 100

            # Cálculo do APR
            apr_h24 = calc_fee_apr(vol_24h, reserve_usd, fee)

            # Registrar linha do dataframe
            all_pools_data.append({
                "name": row["name"],
                "pool": pool_name,
                "token_a": token_a,
                "token_b": token_b,
                "network": network,
                "fee": fee,
                "token_price_usd": token_price_usd,
                "vol_24h": vol_24h,
                "reserve_usd": reserve_usd,
                "apr_24h": apr_h24,
                "price_percentage": price_percentage,
                "dex": dex,
                "contract_token": contract_address,
                "pool_addr": pool_addr,
            })

        # Evitar rate limit
        time.sleep(5)


# -----------------------------
# Criar DataFrame final
# -----------------------------

df_pools = pd.DataFrame(all_pools_data)

print("\n📊 DataFrame final criado com sucesso!")
print(f"\n📊 Total de linhas do DataFrame: {len(df_pools)}")
# print(df_pools.head())

# Inserindo no banco de dados Supabase
data_pools = df_pools.to_dict(orient="records")  # converte rows para dicts

# Convertendo NaN → None antes do upload
def clean_nans(record):
    clean = {}
    for k, v in record.items():
        if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            clean[k] = None
        else:
            clean[k] = v
    return clean

cleaned_data = [clean_nans(row) for row in data_pools]

# Inserindo
batch_size = 500

for i in range(0, len(cleaned_data), batch_size):
    batch = cleaned_data[i:i + batch_size]
    supabase.table("pools_data").upsert(
        batch,
        on_conflict="id"
    ).execute()

print("✅ Upload concluído com sucesso!")

# Automações com Python e Kestra (parte 2) | py_live #057
# Video: 38:00:00 minutos