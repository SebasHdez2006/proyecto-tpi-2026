<#
.SYNOPSIS
    Fija una IP estática en el adaptador virtual de la VPN SoftEther del grupo.

.DESCRIPTION
    Esquema de IPs de la VPN UES (aclación del docente, dic-2026):
      - Red completa: 10.77.0.0/16 — toda 10.77.x.x se comunica entre grupos
        (la separación por hub es solo lógica).
      - 10.77.<grupo>.<100-253> : pool DINÁMICO (DHCP SecureNAT) para clientes.
      - 10.77.<grupo>.<2-99>    : rango reservado para IPs FIJAS de servidores
        (webapps, balanceadores, BD). El grupo debe ponerse de acuerdo.

    Este script replica lo que se hace a mano en ncpa.cpl -> IPv4 -> "Usar la
    siguiente IP": cambia el adaptador de DHCP a estática SIN tocar gateway,
    máscara ni DNS (los toma del lease actual si la VPN está conectada).

    Uso típico (VPN conectada, adaptador con IP dinámica):
        powershell -ExecutionPolicy Bypass -File fijar-ip-vpn.ps1 -Ip 10.77.2.10
    o doble clic en Fijar-IP-VPN.bat (usa 10.77.2.10 por defecto).

    Para volver a IP dinámica:
        powershell -ExecutionPolicy Bypass -File fijar-ip-vpn.ps1 -Dhcp
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    # IP estática a asignar. Default = IP del servidor G2
    # (ver docs/vpn/PLAN-IP-FIJAS-GRUPO2.md).
    [string]$Ip = "10.77.2.10",

    # Nombre del adaptador virtual (SoftEther aparece como "VPN - VPN Client").
    [string]$AdapterName = "VPN - VPN Client",

    # Requeridos solo si la VPN está DESCONECTADA (no hay lease del que leer).
    [string]$Gateway,
    [string[]]$DnsServer,
    [int]$PrefixLength,

    # Vuelve el adaptador a DHCP (deshace la IP fija).
    [switch]$Dhcp,

    # Omite la confirmación interactiva.
    [switch]$Yes
)

$ErrorActionPreference = "Stop"

function Write-Step($msg) { Write-Host ""; Write-Host "== $msg" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "  [ok] $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "  [!!] $msg" -ForegroundColor Yellow }
function Write-Fail($msg) { Write-Host "  [XX] $msg" -ForegroundColor Red }

function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $p  = New-Object Security.Principal.WindowsPrincipal($id)
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function PrefixToMask([int]$prefix) {
    $bytes = for ($i = 0; $i -lt 4; $i++) {
        $bits = [Math]::Max(0, [Math]::Min(8, $prefix - ($i * 8)))
        [byte]((0xFF -shl (8 - $bits)) -band 0xFF)
    }
    return ($bytes | ForEach-Object { $_.ToString() }) -join "."
}

# ---------------------------------------------------------------- 0) admin
Write-Step "0/5 Administrador"
if (-not (Test-Admin)) {
    Write-Warn "Este script necesita admin — relanzando elevado…"
    $elevArgs = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                  "`"$PSCommandPath`"", "-Ip", $Ip,
                  "-AdapterName", "`"$AdapterName`"")
    if ($Dhcp)        { $elevArgs += "-Dhcp" }
    if ($Yes)         { $elevArgs += "-Yes" }
    if ($WhatIfPreference) { $elevArgs += "-WhatIf" }
    if ($Gateway)     { $elevArgs += @("-Gateway", $Gateway) }
    if ($DnsServer)   { $elevArgs += @("-DnsServer", ($DnsServer -join ',')) }
    if ($PrefixLength){ $elevArgs += @("-PrefixLength", "$PrefixLength") }
    Start-Process powershell -Verb RunAs -ArgumentList $elevArgs
    exit 0
}
Write-Ok "proceso elevado"

# ---------------------------------------------------------------- 1) adaptador
Write-Step "1/5 Adaptador VPN"
$adapter = Get-NetAdapter -Name $AdapterName -ErrorAction SilentlyContinue
if (-not $adapter) {
    Write-Fail "No existe el adaptador '$AdapterName'."
    Write-Host "Adaptadores disponibles:"
    Get-NetAdapter | Where-Object Status -ne "Disabled" |
        Format-Table Name, InterfaceDescription, Status -AutoSize
    Write-Host "Si el tuyo tiene otro nombre, usa -AdapterName 'NOMBRE'"
    exit 1
}
$ifIndex = $adapter.ifIndex
Write-Ok "'$AdapterName' (ifIndex $ifIndex, status $($adapter.Status))"

# ------------------------------------------------- 2) config actual (lease)
Write-Step "2/5 Configuración actual del adaptador"
$curIp   = Get-NetIPAddress -InterfaceIndex $ifIndex -AddressFamily IPv4 `
           -ErrorAction SilentlyContinue |
           Where-Object { $_.IPAddress -notlike "169.254.*" } |
           Select-Object -First 1
$curGw   = (Get-NetRoute -InterfaceIndex $ifIndex -AddressFamily IPv4 `
            -DestinationPrefix "0.0.0.0/0" -ErrorAction SilentlyContinue |
            Sort-Object RouteMetric | Select-Object -First 1).NextHop
$curDns  = (Get-DnsClientServerAddress -InterfaceIndex $ifIndex `
            -AddressFamily IPv4 -ErrorAction SilentlyContinue).ServerAddresses |
           Where-Object { $_ -notlike "169.254.*" }

if ($curIp) {
    Write-Ok "IPv4 actual: $($curIp.IPAddress)/$($curIp.PrefixLength) " +
             "(gateway $curGw, DNS: $($curDns -join ', '))"
} else {
    Write-Warn "Sin IPv4 — la VPN probablemente está DESCONECTADA."
    Write-Host "  Conéctala primero para que el script lea gateway/DNS del lease,"
    Write-Host "  o pásalos a mano: -Gateway <gw> -DnsServer <dns1,dns2>"
}

# ------------------------------------------------------------------ 3) validar
Write-Step "3/5 Validación"
if ($Dhcp) {
    Write-Ok "Modo -Dhcp: se volverá el adaptador a IP automática"
} else {
    if ($Ip -notmatch '^\d{1,3}(\.\d{1,3}){3}$') {
        Write-Fail "IP inválida: '$Ip'"; exit 1
    }
    $o = $Ip.Split(".") | ForEach-Object { [int]$_ }
    if ($o[0] -ne 10 -or $o[1] -ne 77) {
        Write-Fail "$Ip no pertenece a la red de la VPN (10.77.0.0/16)"
        exit 1
    }
    if ($o[3] -ge 100 -or $o[3] -le 1) {
        Write-Warn "$Ip está FUERA del rango de servidores (10.77.$($o[2]).2-99)."
        Write-Host "  El docente reservó <100 para IPs fijas de servidores y"
        Write-Host "  100-253 para clientes dinámicos. ¿Es correcto?"
        if (-not $Yes) {
            $r = Read-Host "  Escribe 'SI' para continuar"
            if ($r -ne "SI") { Write-Host "Cancelado."; exit 0 }
        }
    } else {
        Write-Ok "$Ip está en el rango reservado para servidores (2-99)"
    }
    if ($curIp -and $curIp.IPAddress -eq $Ip) {
        Write-Ok "El adaptador ya tiene esa IP — nada que hacer"
        exit 0
    }
}

# ------------------------------------------------------- 4) resolver params
Write-Step "4/5 Parámetros finales"
$mask   = $null; $gw = $null; $dns = @()

if (-not $Dhcp) {
    # Prefijo: el del lease actual, si no el indicado, si no /24
    if (-not $PrefixLength) {
        $PrefixLength = if ($curIp) { $curIp.PrefixLength } else { 24 }
    }
    $mask = PrefixToMask $PrefixLength
    Write-Ok "prefijo /$PrefixLength → máscara $mask"

    # Gateway: parámetro > lease actual
    $gw = if ($Gateway) { $Gateway } else { $curGw }
    if (-not $gw) {
        Write-Fail "No se detectó gateway (VPN desconectada?)."
        Write-Host "  Conecta la VPN o indica -Gateway <ip-del-gateway>"
        exit 1
    }
    Write-Ok "gateway: $gw"

    # DNS: parámetro > lease actual (admite "1.1.1.1,8.8.8.8" o lista)
    $dns = if ($DnsServer) { $DnsServer } else { @($curDns) }
    $dns = @($dns | ForEach-Object { "$_" -split ',' } |
             ForEach-Object { $_.Trim() } | Where-Object { $_ })
    if (-not $dns -or $dns.Count -eq 0) {
        Write-Fail "No se detectaron DNS (VPN desconectada?)."
        Write-Host "  Conecta la VPN o indica -DnsServer <dns1>[,<dns2>...]"
        Write-Host "  (el DNS del aula es Technitium, p.ej. 10.77.0.2)"
        exit 1
    }
    Write-Ok "DNS: $($dns -join ', ')"
}

# ------------------------------------------------------------- 5) aplicar
Write-Step "5/5 Aplicando"
$commands = @()
if ($Dhcp) {
    $commands += "netsh interface ip set address `"$AdapterName`" dhcp"
    $commands += "netsh interface ip set dnsservers `"$AdapterName`" dhcp"
    Write-Host "  Volver a DHCP:"
} else {
    $commands += "netsh interface ip set address `"$AdapterName`" static $Ip $mask $gw"
    $commands += "netsh interface ip set dnsservers `"$AdapterName`" static $($dns[0])"
    for ($i = 1; $i -lt $dns.Count; $i++) {
        $commands += "netsh interface ip add dnsservers `"$AdapterName`" $($dns[$i]) index=$($i+1)"
    }
    Write-Host "  Fijar $Ip/$PrefixLength (gw $gw, dns $($dns -join ',')):"
}
$commands | ForEach-Object { Write-Host "    $_" }

if (-not $PSCmdlet.ShouldProcess($AdapterName, "cambiar configuración IP")) {
    Write-Host "`n(-WhatIf: no se aplicó nada)"; exit 0
}
if (-not $Yes) {
    $r = Read-Host "`n¿Aplicar? [s/N]"
    if ($r -notmatch '^[sS]') { Write-Host "Cancelado — no se tocó nada."; exit 0 }
}

foreach ($c in $commands) {
    Write-Host "  > $c"
    cmd /c $c | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Fail "falló: $c"; exit 1 }
}

# --------------------------------------------------------------- verificación
Write-Step "Verificación"
Start-Sleep -Milliseconds 500
$now = Get-NetIPAddress -InterfaceIndex $ifIndex -AddressFamily IPv4 `
       -ErrorAction SilentlyContinue |
       Where-Object { $_.IPAddress -notlike "169.254.*" } |
       Select-Object -First 1
if ($Dhcp) {
    if ($now -and $now.PrefixOrigin -ne "Dhcp") {
        Write-Warn "Sigue sin verse como DHCP — reconecta la VPN y revisa ipconfig"
    } else {
        Write-Ok "Adaptador de vuelta a DHCP — al reconectar la VPN pedirá IP del pool"
    }
} elseif ($now -and $now.IPAddress -eq $Ip) {
    Write-Ok "IP fija aplicada: $Ip/$($now.PrefixLength)"
    Write-Host ""
    Write-Host "Siguientes pasos (una sola vez):"
    Write-Host "  1. Reconecta la VPN si estaba desconectada y verifica:"
    Write-Host "       ipconfig | findstr 10.77    → debe mostrar $Ip"
    Write-Host "  2. Ejecuta el launcher para propagar la IP a los .env:"
    Write-Host "       python launcher/app.py   (o Arrancar-Servidor.bat)"
    Write-Host "  3. Botones del launcher: 'Regenerar cert' + 'Actualizar Keycloak'"
    Write-Host "  4. Avisar al grupo la nueva URL y pedir al docente el registro DNS"
    Write-Host "     (registro-g2.campus.dpdns.org → $Ip)"
    Write-Host "  Detalle completo: docs/vpn/PLAN-IP-FIJAS-GRUPO2.md"
} else {
    Write-Fail "La IP no quedó aplicada como se esperaba."
    Get-NetIPAddress -InterfaceIndex $ifIndex -AddressFamily IPv4 |
        Format-Table IPAddress, PrefixLength, PrefixOrigin, SuffixOrigin -AutoSize
    exit 1
}
