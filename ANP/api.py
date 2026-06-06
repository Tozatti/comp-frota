import os
from pathlib import Path

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

from anp_data import preco_ultima_semana, preco_historico

load_dotenv()

app = FastAPI(
    title="API de Preços de Combustíveis - ANP",
    description="Preço médio do Diesel S-10 em Curitiba, basedo nos dados abertos da ANP.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/")
def index():
    from fastapi.responses import HTMLResponse, RedirectResponse
    html_path = static_dir / "index.html"
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text("utf-8"))
    return {"erro": "pagina nao encontrada"}


@app.get("/api/v1/diesel/curitiba/ultima")
def ultima_semana():
    dados = preco_ultima_semana()
    if dados is None:
        raise HTTPException(
            status_code=503,
            detail={
                "erro": "dados_indisponiveis",
                "mensagem": "Nao foi possivel obter dados da ANP. "
                "Tente novamente mais tarde.",
            },
        )
    return dados


@app.get("/api/v1/diesel/curitiba/historico")
def historico(
    data_inicio: str | None = Query(
        None, description="Data inicial (AAAA-MM-DD)"
    ),
    data_fim: str | None = Query(
        None, description="Data final (AAAA-MM-DD)"
    ),
):
    registros = preco_historico(data_inicio, data_fim)
    return {
        "municipio": "CURITIBA",
        "estado": "PR",
        "produto": "OLEO DIESEL S10",
        "total_semanas": len(registros),
        "registros": registros,
    }


@app.get("/api/v1/diesel/curitiba/tudo")
def tudo():
    registros = preco_historico()
    if not registros:
        raise HTTPException(
            status_code=503,
            detail={
                "erro": "dados_indisponiveis",
                "mensagem": "Nao foi possivel obter dados da ANP.",
            },
        )
    return {
        "municipio": "CURITIBA",
        "estado": "PR",
        "produto": "OLEO DIESEL S10",
        "total_semanas": len(registros),
        "registros": registros,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORTA", "8081"))
    print(f"Tentando iniciar na porta {port}...")
    try:
        uvicorn.run("api:app", host="0.0.0.0", port=port, reload=True)
    except PermissionError:
        import sys
        print(f"ERRO: Porta {port} bloqueada. Tente outra porta.")
        print("Edite o arquivo .env e altere PORTA para um valor diferente.")
        print("Portas sugeridas: 54321, 45678, 34567, 23456")
        sys.exit(1)
