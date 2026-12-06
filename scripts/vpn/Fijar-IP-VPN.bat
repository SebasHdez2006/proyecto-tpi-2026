@echo off
REM Fija la IP estatica del adaptador VPN (SoftEther) — doble clic.
REM Default del script: 10.77.2.10 (IP fija del servidor G2, rango 2-99).
REM Otros usos:
REM   Fijar-IP-VPN.bat -Ip 10.77.2.11        otra IP fija
REM   Fijar-IP-VPN.bat -Dhcp                  volver a IP dinamica
REM   Fijar-IP-VPN.bat -WhatIf                simular sin aplicar
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0fijar-ip-vpn.ps1" %*
pause
