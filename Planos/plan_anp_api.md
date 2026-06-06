# Plano: API de Preço Médio do Diesel S-10 em Curitiba (ANP)

## Objetivo
API REST que retorna o preço médio do Diesel S-10 em Curitiba com base nos dados abertos da ANP.

## Fonte de Dados
ANP publica CSVs semanais por posto revendedor:
- **Últimas 4 semanas**: `.../qus/ultimas-4-semanas-diesel-gnv.csv`
- **Mensais (2023+)**: `.../dsan/{ano}/precos-diesel-gnv-{mes}.csv` (2023-2025) / `.../dsan/{ano}/{mes}-dados-abertos-precos-diesel-gnv.{csv|xlsx}` (2026+)
- **Semestrais (2004-2022)**: `.../dsas/ca/ca-{ano}-{semestre}.csv` (2004-2024) / `.zip` (2025+)

## Formato do CSV
- Delimitador: `;`
- Encoding: `utf-8-sig` (BOM)
- Decimal: `,`
- Colunas: `Regiao - Sigla;Estado - Sigla;Municipio;Revenda;CNPJ da Revenda;...;Produto;Data da Coleta;Valor de Venda;...`
- Dados por posto (não agregados) → agregação por semana no código

## Estrutura de Arquivos

```
ANP/
├── requirements.txt       # fastapi, uvicorn, pandas, httpx, openpyxl, python-dotenv, pyarrow
├── .env                   # CAMINHO_CACHE=D:\14 -Github\01 teste\TozaHome
├── anp_data.py            # Download, parse, cache dos CSVs
├── api.py                 # Servidor FastAPI
└── iniciar_api.bat        # Atalho para iniciar

Cache: D:\14 -Github\01 teste\TozaHome\diesel_curitiba.parquet
```

## Endpoints

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/api/v1/diesel/curitiba/ultima` | Preço médio da última semana |
| GET | `/api/v1/diesel/curitiba/historico?data_inicio=&data_fim=` | Histórico com filtro |
| GET | `/api/v1/diesel/curitiba/tudo` | Todo histórico disponível |
| GET | `/health` | Health check |
| GET | `/docs` | Swagger UI |

## Como Usar
```bash
cd D:\07 - ESTUDO\Phyton\30042026_valida\ANP
pip install -r requirements.txt
python api.py
# ou: uvicorn api:app --reload --host 0.0.0.0 --port 8765
```
Ou execute `iniciar_api.bat`.
