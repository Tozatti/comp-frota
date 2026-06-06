@echo off
title API ANP - Diesel Curitiba
cd /d "D:\07 - ESTUDO\Phyton\30042026_valida\ANP"
echo Instalando dependencias...
pip install -r requirements.txt > nul 2>&1
echo.
echo ========================================
echo  API ANP - Preco Diesel S-10 Curitiba
echo  Porta configurada em .env (PORTA)
echo  Documentacao: http://localhost:8081/docs
echo  Pagina:      http://localhost:8081/
echo  Saude:        http://localhost:8081/health
echo ========================================
echo.
python api.py
pause
