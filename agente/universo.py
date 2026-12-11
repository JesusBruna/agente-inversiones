"""Qué mira el agente además de tu cartera."""

# Panorama global (Yahoo Finance)
MACRO = {
    "S&P 500": "^GSPC", "Nasdaq": "^IXIC", "Dow Jones": "^DJI", "VIX (miedo)": "^VIX",
    "Tasa 10 años EE.UU.": "^TNX", "Índice dólar (DXY)": "DX-Y.NYB",
    "Euro Stoxx 50": "^STOXX50E", "Nikkei": "^N225", "Hang Seng": "^HSI", "Bovespa": "^BVSP",
    "Merval": "^MERV", "Petróleo Brent": "BZ=F", "Petróleo WTI": "CL=F", "Oro": "GC=F",
    "Soja": "ZS=F", "Cobre": "HG=F",
}

# ADRs argentinos (en USD, Wall Street)
ADRS_AR = ["YPF", "VIST", "PAM", "TGS", "CEPU", "EDN", "GGAL", "BMA", "BBAR", "SUPV",
           "TEO", "LOMA", "CRESY", "IRS", "TX", "GLOB", "MELI"]

# CEDEARs de calidad para buscar oportunidades (perfil conservador-moderado)
CEDEARS_CALIDAD = ["SPY", "QQQ", "DIA", "IWM", "EEM", "EWZ", "XLE", "XLV", "XLP", "XLF", "GLD", "IBIT",
                   "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "BRK-B", "JPM", "V", "MA",
                   "KO", "PEP", "PG", "JNJ", "ABBV", "LLY", "UNH", "WMT", "COST", "MCD",
                   "XOM", "CVX", "AVGO", "TSM", "ASML", "ORCL", "ADBE", "NFLX", "DIS", "NKE",
                   "UBER", "TSLA", "BABA", "VALE", "PBR", "NU"]

# Mapa símbolo Yahoo -> símbolo CEDEAR en BYMA (cuando difiere)
YAHOO_A_CEDEAR = {"BRK-B": "BRKB", "GOOGL": "GOOGL", "IBIT": "IBIT"}

# Bonos soberanos en USD (panel data912 arg_bonds, especie D = dólar MEP)
SOBERANOS_USD = ["AO27D", "AO28D", "AL29D", "GD29D", "AL30D", "GD30D", "AL35D", "GD35D",
                 "AE38D", "GD38D", "AL41D", "GD41D", "GD46D", "BPY6D", "BPD7D"]

# Prefijos de ON por emisor de buena calidad (panel arg_corp, especie D)
EMISORES_ON = {
    "YPF": ["YCA", "YMC", "YM3", "YFC", "YMCX", "YCAM"],
    "Pampa": ["MGC", "MGO"], "TGS": ["TSC"], "Vista": ["VSC"], "Pan American": ["PNX", "PND", "PNM"],
    "Telecom": ["TLC"], "Tecpetrol": ["TTC"], "Pluspetrol": ["PLC"], "Arcor": ["RCC"],
    "Genneia": ["GN4", "GNC"], "CGC": ["CP3", "CP2"], "Capex": ["CAC"], "IRSA": ["IRC"],
    "Banco Galicia": ["BYC", "BGC"], "John Deere": ["DEC"], "Toyota": ["TYC"],
    "Oldelval": ["OLC"],
}

NOTICIAS_MACRO = [
    ("mercados Wall Street Fed", "es-419", "AR"),
    ("economía argentina dólar riesgo país BCRA", "es-419", "AR"),
    ("Merval acciones argentinas bonos", "es-419", "AR"),
    ("stock market today", "en-US", "US"),
]
