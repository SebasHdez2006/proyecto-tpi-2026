@echo off
REM Fija la IP estatica del adaptador VPN (SoftEther) en modo SPLIT TUNNEL
REM (sin gateway por defecto + ruta 10.77.0.0/16 -> 10.77.2.1) — doble clic.
REM Default del script: 10.77.2.10 (IP fija del servidor G2, rango 2-99).
REM Otros usos:
REM   Fijar-IP-VPN.bat -Ip 10.77.2.11        otra IP fija
REM   Fijar-IP-VPN.bat -Dhcp                  volver a IP dinamica
REM   Fijar-IP-VPN.bat -WhatIf                simular sin aplicar
REM   Fijar-IP-VPN.bat -SkipRoute16           no crear la ruta /16
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0fijar-ip-vpn.ps1" %*
pause
