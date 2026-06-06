@echo off
title Liberar Firewall - API ANP Diesel
echo ========================================
echo  Liberando porta 8080 no Firewall
echo  Execute como ADMINISTRADOR!
echo ========================================
echo.
netsh advfirewall firewall add rule name="API ANP Diesel" dir=in action=allow protocol=TCP localport=8081
echo.
if %errorlevel% equ 0 (
    echo  Regra criada com sucesso!
    echo  Porta 8080 liberada no firewall.
) else (
    echo  ERRO: Execute este script como Administrador.
    echo  Clique com o botao direito > "Executar como administrador"
)
echo.
pause
