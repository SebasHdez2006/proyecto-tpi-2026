<#
.SYNOPSIS
    Fija una IP estática en el adaptador virtual de la VPN SoftEther del grupo
    en modo SPLIT TUNNEL (sin gateway por defecto).

.DESCRIPTION
    Esquema de IPs de la VPN UES (aclaración del docente, dic-2026):
      - Red completa: 10.77.0.0/16 — toda 10.77.x.x se comunica entre grupos
        (la separación por hub es solo lógica).
      - 10.77.<grupo>.<100-253> : pool DINÁMICO (DHCP SecureNAT) para clientes.
      - 10.77.<grupo>.<2-99>    : rango reservado para IPs FIJAS de servidores
        (webapps, balanceadores, BD). El grupo debe ponerse de acuerdo.

    SPLIT TUNNEL — IMPORTANTE:
      El adaptador VPN NO debe tener gateway por defecto. La VPN solo sirve
      para alcanzar 10.77.0.0/16; el internet del equipo debe seguir saliendo
      por Wi-Fi/Ethernet. Si el adaptador tiene gateway 10.77.2.1 y el túnel
      está caído (o el adaptador queda habilitado sin sesión), Windows enruta
      TODO el tráfico a un gateway inalcanzable: se cae internet, DNS y las
      apps que dependen de él.

      Para seguir alcanzando OTROS grupos (10.77.1.x, 10.77.3.x, etc.) el
      script agrega una ruta persistente 10.77.0.0/16 -> gateway del hub
      (10.77.2.1 por defecto, -HubGateway para otro). Así el tráfico a
      10.77.x.x siempre va por la VPN — incluso nunca se "filtra" a internet.
      Cuando el túnel está arriba, el hub enruta; cuando está abajo, esas
      rutas quedan negras (correcto: no hay nada que hacer sin VPN).

    Uso típico (VPN conectada o no — el script no necesita lease):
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

    # Gateway del hub del grupo: next-hop de la ruta 10.77.0.0/16.
    # G2 = 10.77.2.1 (ver Guia_Prueba_VPN_SoftEther_UES.md).
    [string]$HubGateway = "10.77.2.1",

    # No agregar la ruta persistente 10.77.0.0/16 (solo la /24 on-link).
    [switch]$SkipRoute16,

    # Requeridos solo si no hay config previa de la que leer DNS.
    [string[]]$DnsServer,
    [int]$PrefixLength,

    # Vuelve el adaptador a DHCP (deshace la IP fija y la ruta /16).
    [switch]$Dhcp,

    # Omite la confirmación interactiva.
    [switch]$Yes
)

$ErrorActionPreference = "Stop"

# ---------------------------------------------------------------- utilidades
function Write-Step($msg) { Write-Host ""; Write-Host "== $msg" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "  [ok] $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "  [!!] $msg" -ForegroundColor Yellow }
function Write-Fail($msg) { Write-Host "  [XX] $msg" -ForegroundColor Red }

# True si el proceso actual corre como administrador (necesario para
# New-NetIPAddress, rutas y registro).
function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $p  = New-Object Security.Principal.WindowsPrincipal($id)
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Convierte prefijo CIDR (/24) a máscara punteada (255.255.255.0).
function PrefixToMask([int]$prefix) {
    $bytes = for ($i = 0; $i -lt 4; $i++) {
        $bits = [Math]::Max(0, [Math]::Min(8, $prefix - ($i * 8)))
        [byte]((0xFF -shl (8 - $bits)) -band 0xFF)
    }
    return ($bytes | ForEach-Object { $_.ToString() }) -join "."
}

# ---------------------------------------------------------------- 0) admin
Write-Step "0/6 Administrador"
if (-not (Test-Admin)) {
    # Relanzar elevado propagando TODOS los parámetros.
    Write-Warn "Este script necesita admin — relanzando elevado…"
    $elevArgs = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                  "`"$PSCommandPath`"",
                  "-Ip", $Ip,
                  "-AdapterName", "`"$AdapterName`"",
                  "-HubGateway", $HubGateway)
    if ($Dhcp)         { $elevArgs += "-Dhcp" }
    if ($Yes)          { $elevArgs += "-Yes" }
    if ($WhatIfPreference) { $elevArgs += "-WhatIf" }
    if ($SkipRoute16)  { $elevArgs += "-SkipRoute16" }
    if ($DnsServer)    { $elevArgs += @("-DnsServer", ($DnsServer -join ',')) }
    if ($PrefixLength) { $elevArgs += @("-PrefixLength", "$PrefixLength") }
    Start-Process powershell -Verb RunAs -ArgumentList $elevArgs
    exit 0
}
Write-Ok "proceso elevado"

# ---------------------------------------------------------------- 1) adaptador
Write-Step "1/6 Adaptador VPN"
$adapter = Get-NetAdapter -Name $AdapterName -ErrorAction SilentlyContinue
if (-not $adapter) {
    Write-Fail "No existe el adaptador '$AdapterName'."
    Write-Host "Adaptadores disponibles:"
    Get-NetAdapter | Where-Object Status -ne "Disabled" |
        Format-Table Name, InterfaceDescription, Status -AutoSize
    Write-Host "Si el tuyo tiene otro nombre, usa -AdapterName 'NOMBRE'"
    exit 1
}
$ifIndex   = $adapter.ifIndex
$ifGuid    = $adapter.InterfaceGuid
$ifRegPath = "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces\$ifGuid"
Write-Ok "'$AdapterName' (ifIndex $ifIndex, status $($adapter.Status))"

# Habilitar si está disabled: la config estática debe quedar lista para
# cuando el túnel se conecte (y no depende del estado del adaptador).
if ($adapter.Status -eq "Disabled") {
    Write-Host "  adaptador deshabilitado — habilitando…"
    Enable-NetAdapter -Name $AdapterName
    Start-Sleep -Seconds 2
    $adapter = Get-NetAdapter -Name $AdapterName
}

# ------------------------------------------------- 2) config actual (lease)
Write-Step "2/6 Configuración actual del adaptador"
# La IP/DNS actuales vienen del lease DHCP del túnel (o de la config previa).
# Si la VPN está desconectada no hay lease: se usan los defaults.
$curIp  = Get-NetIPAddress -InterfaceIndex $ifIndex -AddressFamily IPv4 `
          -ErrorAction SilentlyContinue |
          Where-Object { $_.IPAddress -notlike "169.254.*" } |
          Select-Object -First 1
$curDns = (Get-DnsClientServerAddress -InterfaceIndex $ifIndex `
           -AddressFamily IPv4 -ErrorAction SilentlyContinue).ServerAddresses |
          Where-Object { $_ -notlike "169.254.*" }

if ($curIp) {
    Write-Ok "IPv4 actual: $($curIp.IPAddress)/$($curIp.PrefixLength) " +
             "(DNS: $($curDns -join ', '))"
} else {
    Write-Warn "Sin IPv4 — la VPN probablemente está DESCONECTADA."
    Write-Host "  No es problema: la IP fija se aplica igual y se activa al"
    Write-Host "  conectar el túnel. DNS por defecto: 10.77.0.2 (DNS del aula)"
}

# ------------------------------------------------------------------ 3) validar
Write-Step "3/6 Validación"
if ($Dhcp) {
    Write-Ok "Modo -Dhcp: se volverá el adaptador a IP automática"
} else {
    # Validar formato IPv4 y pertenencia a la red de la VPN.
    if ($Ip -notmatch '^\d{1,3}(\.\d{1,3}){3}$') {
        Write-Fail "IP inválida: '$Ip'"; exit 1
    }
    $o = $Ip.Split(".") | ForEach-Object { [int]$_ }
    if ($o[0] -ne 10 -or $o[1] -ne 77) {
        Write-Fail "$Ip no pertenece a la red de la VPN (10.77.0.0/16)"
        exit 1
    }
    # Rango reservado: <100 para servidores, 100-253 para clientes DHCP.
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
        Write-Ok "El adaptador ya tiene esa IP — solo se verifican rutas/DNS"
    }
}

# ------------------------------------------------------- 4) resolver params
Write-Step "4/6 Parámetros finales"
$dns = @()
if (-not $Dhcp) {
    # Prefijo: el indicado o /24 (la VPN G2 usa /24, ver guía del docente)
    if (-not $PrefixLength) {
        $PrefixLength = if ($curIp) { $curIp.PrefixLength } else { 24 }
    }
    $mask = PrefixToMask $PrefixLength
    Write-Ok "prefijo /$PrefixLength → máscara $mask (SIN gateway por defecto)"

    # DNS: parámetro > config actual > DNS del aula
    $dns = if ($DnsServer) { @($DnsServer) } else { @($curDns) }
    $dns = @($dns | ForEach-Object { "$_" -split ',' } |
             ForEach-Object { $_.Trim() } | Where-Object { $_ })
    if (-not $dns -or $dns.Count -eq 0) { $dns = @("10.77.0.2") }
    Write-Ok "DNS: $($dns -join ', ')"

    if (-not $SkipRoute16) {
        Write-Ok "ruta persistente: 10.77.0.0/16 -> $HubGateway (por $AdapterName)"
    }
}

# ------------------------------------------------------------- 5) aplicar
Write-Step "5/6 Aplicando"
if ($Dhcp) {
    Write-Host "  Volver a DHCP + quitar ruta 10.77.0.0/16 + reactivar APIPA:"
} else {
    Write-Host "  Fijar $Ip/$PrefixLength (sin gateway) + DNS $($dns -join ',')" +
             $(if ($SkipRoute16) { "" } else { " + ruta 10.77.0.0/16->$HubGateway" }) + ":"
}

if (-not $PSCmdlet.ShouldProcess($AdapterName, "cambiar configuración IP")) {
    Write-Host "`n(-WhatIf: no se aplicó nada)"; exit 0
}
if (-not $Yes) {
    $r = Read-Host "`n¿Aplicar? [s/N]"
    if ($r -notmatch '^[sS]') { Write-Host "Cancelado — no se tocó nada."; exit 0 }
}

# Quitar rutas default que este adaptador pudiera tener (la causa del
# corte de internet cuando el túnel está caído).
Get-NetRoute -InterfaceIndex $ifIndex -AddressFamily IPv4 `
    -DestinationPrefix "0.0.0.0/0" -ErrorAction SilentlyContinue |
    ForEach-Object {
        Write-Host "  > quitando gateway por defecto $($_.NextHop)"
        Remove-NetRoute -InterfaceIndex $ifIndex -DestinationPrefix "0.0.0.0/0" `
            -NextHop $_.NextHop -Confirm:$false -ErrorAction SilentlyContinue
    }

if ($Dhcp) {
    # Modo deshacer: DHCP + DNS automático + sin ruta /16 + APIPA activo.
    Set-NetIPInterface -InterfaceIndex $ifIndex -Dhcp Enabled
    Set-DnsClientServerAddress -InterfaceIndex $ifIndex -ResetServerAddresses
    Get-NetRoute -InterfaceIndex $ifIndex -AddressFamily IPv4 `
        -DestinationPrefix "10.77.0.0/16" -ErrorAction SilentlyContinue |
        Remove-NetRoute -Confirm:$false -ErrorAction SilentlyContinue
    # route delete quita la entrada persistente de registry; netsh borra
    # la ruta persistente guardada en la interfaz
    cmd /c "route delete 10.77.0.0 mask 255.255.0.0 2>&1" | Out-Null
    cmd /c "netsh interface ipv4 delete route prefix=10.77.0.0/16 interface=`"$AdapterName`"" 2>&1 | Out-Null
    if (Test-Path $ifRegPath) {
        Remove-ItemProperty -Path $ifRegPath -Name "IPAutoconfigurationEnabled" `
            -ErrorAction SilentlyContinue
    }
} else {
    # Limpiar IPv4 existentes (incl. APIPA) y poner la fija SIN gateway
    Get-NetIPAddress -InterfaceIndex $ifIndex -AddressFamily IPv4 `
        -ErrorAction SilentlyContinue |
        Remove-NetIPAddress -Confirm:$false -ErrorAction SilentlyContinue
    New-NetIPAddress -InterfaceIndex $ifIndex -IPAddress $Ip `
        -PrefixLength $PrefixLength | Out-Null
    Set-DnsClientServerAddress -InterfaceIndex $ifIndex -ServerAddresses $dns

    # DHCP off en el adaptador: si quedara habilitado, el cliente DHCP
    # intenta renovar sin túnel, falla y Windows asigna APIPA (169.254.x.x)
    Set-NetIPInterface -InterfaceIndex $ifIndex -AddressFamily IPv4 `
        -Dhcp Disabled

    # Desactivar APIPA (169.254.x.x) para que no reaparezca al habilitar
    if (Test-Path $ifRegPath) {
        Set-ItemProperty -Path $ifRegPath -Name "IPAutoconfigurationEnabled" `
            -Value 0 -Type DWord -ErrorAction SilentlyContinue
    }

    # Ruta persistente 10.77.0.0/16 -> gateway del hub (cubre otros grupos
    # además del propio /24 on-link). Se usa `netsh interface ipv4 add route
    # store=persistent`: guarda la ruta EN el almacén persistente de la
    # interfaz (sobrevive reinicios y se re-aplica al subir el adaptador).
    # OJO: `route add -p` no guarda la interfaz y puede quedar atada a
    # Wi-Fi si el adaptador VPN está caído al ejecutarlo; y
    # New-NetRoute -PolicyStore PersistentStore no existe en este Windows.
    if (-not $SkipRoute16) {
        # 1) Quitar CUALQUIER ruta /16 existente: en otra interfaz quedó mal
        #    puesta (p.ej. Wi-Fi si se usó route.exe sin IF), y en este
        #    adaptador puede haber una solo-activa que no sobrevive reboot.
        Get-NetRoute -AddressFamily IPv4 -DestinationPrefix "10.77.0.0/16" `
            -ErrorAction SilentlyContinue |
            ForEach-Object {
                if ($_.InterfaceIndex -ne $ifIndex) {
                    Write-Host "  > quitando ruta /16 mal puesta en $($_.InterfaceAlias)"
                }
                Remove-NetRoute -InterfaceIndex $_.InterfaceIndex `
                    -DestinationPrefix "10.77.0.0/16" -NextHop $_.NextHop `
                    -Confirm:$false -ErrorAction SilentlyContinue
            }
        cmd /c "route delete 10.77.0.0 mask 255.255.0.0 2>&1" | Out-Null
        cmd /c "netsh interface ipv4 delete route prefix=10.77.0.0/16 interface=`"$AdapterName`"" 2>&1 | Out-Null

        # 2) Agregar persistente atada al adaptador (idempotente: siempre
        #    delete+add para normalizar activa vs persistente)
        cmd /c "netsh interface ipv4 add route prefix=10.77.0.0/16 interface=`"$AdapterName`" nexthop=$HubGateway metric=1 store=persistent" 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  > ruta 10.77.0.0/16 -> $HubGateway (persistente en $AdapterName)"
        } else {
            Write-Warn "no se pudo crear la ruta /16 automáticamente."
            Write-Host "  Agrégala a mano si otros grupos no responden:"
            Write-Host "    netsh interface ipv4 add route prefix=10.77.0.0/16 interface=`"$AdapterName`" nexthop=$HubGateway store=persistent"
        }
    }
}

# --------------------------------------------------------------- verificación
Write-Step "Verificación"
Start-Sleep -Milliseconds 800
# Releer el estado real del adaptador tras aplicar los cambios.
$now = Get-NetIPAddress -InterfaceIndex $ifIndex -AddressFamily IPv4 `
       -ErrorAction SilentlyContinue |
       Where-Object { $_.IPAddress -notlike "169.254.*" } |
       Select-Object -First 1
$gwLeft = Get-NetRoute -InterfaceIndex $ifIndex -AddressFamily IPv4 `
          -DestinationPrefix "0.0.0.0/0" -ErrorAction SilentlyContinue

if ($Dhcp) {
    if ($now -and $now.PrefixOrigin -ne "Dhcp") {
        Write-Warn "Sigue sin verse como DHCP — reconecta la VPN y revisa ipconfig"
    } else {
        Write-Ok "Adaptador de vuelta a DHCP — al reconectar la VPN pedirá IP del pool"
    }
} else {
    $ok = $true
    if ($now -and $now.IPAddress -eq $Ip) {
        Write-Ok "IP fija aplicada: $Ip/$($now.PrefixLength)"
    } else {
        Write-Fail "La IP no quedó aplicada como se esperaba."; $ok = $false
    }
    if ($gwLeft) {
        Write-Fail "QUEDÓ un gateway por defecto en el adaptador VPN —" +
                   " eso corta internet sin túnel. Quitarlo a mano."
        $ok = $false
    } else {
        Write-Ok "sin gateway por defecto (split tunnel)"
    }
    Get-NetIPAddress -InterfaceIndex $ifIndex -AddressFamily IPv4 |
        Format-Table IPAddress, PrefixLength, PrefixOrigin -AutoSize
    Get-NetRoute -InterfaceIndex $ifIndex -AddressFamily IPv4 |
        Where-Object { $_.DestinationPrefix -ne "224.0.0.0/4" -and
                       $_.DestinationPrefix -ne "255.255.255.255/32" } |
        Format-Table DestinationPrefix, NextHop, RouteMetric -AutoSize
    if ($ok) {
        Write-Host ""
        Write-Host "Siguientes pasos (una sola vez):"
        Write-Host "  1. Conecta la VPN y verifica:"
        Write-Host "       ipconfig | findstr 10.77    → debe mostrar $Ip"
        Write-Host "  2. Ejecuta el launcher para propagar la IP a los .env:"
        Write-Host "       python launcher/app.py   (o Arrancar-Servidor.bat)"
        Write-Host "  3. Botones del launcher: 'Regenerar cert' + 'Actualizar Keycloak'"
        Write-Host "  4. Avisar al grupo la nueva URL y pedir al docente el registro DNS"
        Write-Host "     (registro-g2.campus.dpdns.org → $Ip)"
        Write-Host "  Detalle completo: docs/vpn/PLAN-IP-FIJAS-GRUPO2.md"
    } else { exit 1 }
}
