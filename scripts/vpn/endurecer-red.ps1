<#
.SYNOPSIS
    Cierra la exposición remota innecesaria del PC del servidor del grupo.

.DESCRIPTION
    La VPN UES es una red plana 10.77.0.0/16: cualquier cliente de cualquier
    grupo puede alcanzar cualquier IP:puerto de este equipo. Windows deja
    muchos servicios escuchando en 0.0.0.0 y sus reglas de firewall "Permitir"
    habilitadas en el perfil Público (el de la VPN y del Wi-Fi).

    Este script endurece el host SIN romper el proyecto ni el uso local:

      1. Servicios/debug: detiene y deshabilita "Simple TCP/IP Services"
         (tcpsvcs: echo/daytime/chargen en 7,9,13,17,19 — resto de laboratorio).

      2. Docker Desktop Backend (com.docker.backend.exe): sus reglas
         "Allow Any-port, RemoteIP=Any" dejan TODOS los puertos publicados
         por compose alcanzables desde cualquier IP. Se restringen a
         10.77.0.0/16 → solo la VPN del campus llega a 9443/8081; localhost
         sigue funcionando (exento de reglas inbound) y la LAN doméstica
         queda fuera. Otros grupos SÍ llegan: es requisito para svc_*.

      3. Deshabilita reglas inbound-Allow con RemoteIP=Any de servicios que
         no necesita este equipo:
           - IIS/HTTP.sys      : puertos 80/443 (W3SVC corre la página por
                                defecto → fingerprinting + superficie)
           - WMS/MultiPoint    : 8443/3702 (administración remota WMS)
           - SQL Server        : 1433/1435 (hay instancia local para otras
                                materias; localhost sigue funcionando)
           - Hyper-V remoto    : 2179/6600/135/WMI (vmms local intacto —
                                Docker/WSL2 no usa estas reglas)
           - Escritorio remoto : 3389/RdpSa (termsrv ni siquiera escucha;
                                si un día se activa RDP, no queda abierto)
           - MSMQ               : mqsvc Any-port
           - SoftEther SERVER   : vpnserver_x64/vpnsmgr/vpncmd del paquete
                                Server (el CLIENTE vpnclient no se toca)
           - CDP/mdeserver      : plataforma de dispositivos conectados y
                                "Transmitir en dispositivo" en perfil Público

      4. "Optimización de distribución" (7680): RemoteIP Any → LocalSubnet
         (sigue sirviendo para la LAN; la VPN ya no puede usar este PC como
         fuente de actualizaciones).

    NO toca: reglas de apps del usuario (IDEs, Spotify, Zoom, cloudflared,
    nginx del POC, etc.), ni servicios que puedan usar otras materias
    (sqlservr, postgres, mqsvc siguen corriendo — solo se les cierra el
    acceso REMOTO; en perfil Público ya estaban bloqueados salvo las reglas
    deshabilitadas aquí).

    Uso:  powershell -ExecutionPolicy Bypass -File endurecer-red.ps1 [-WhatIf]
    Reversible: cada regla deshabilitada se rehabilita con
    Enable-NetFirewallRule -DisplayName "<nombre>".
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param()

$ErrorActionPreference = "Continue"
# Red plana de la VPN UES: todo 10.77.x.x se ve entre grupos (ver AGENTS.md).
$VPN_NET = "10.77.0.0/16"

# True si el proceso actual corre como administrador (necesario para
# firewall y servicios).
function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $p  = New-Object Security.Principal.WindowsPrincipal($id)
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}
if (-not (Test-Admin)) {
    # Relanzar elevado preservando -WhatIf si se pidió.
    Write-Host "Se necesita admin — relanzando elevado…" -ForegroundColor Yellow
    $a = "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    if ($WhatIfPreference) { $a += " -WhatIf" }
    Start-Process powershell -Verb RunAs -ArgumentList $a
    exit 0
}
Start-Transcript -Path "$env:TEMP\endurecer-red.log" -Force | Out-Null

$disabled = @(); $restricted = @(); $missed = @()

# OJO: en este PS no se puede combinar -DisplayName con -Direction/-Action/
# -Enabled (AmbiguousParameterSet) — filtrar por propiedades en Where-Object.
function Get-InboundAllowRules([string]$pattern) {
    """Reglas inbound Allow habilitadas cuyo DisplayName matchea el patrón."""
    Get-NetFirewallRule -DisplayName $pattern -ErrorAction SilentlyContinue |
        Where-Object { $_.Direction -eq 'Inbound' -and $_.Action -eq 'Allow' -and
                       $_.Enabled -eq 'True' }
}

function Disable-RulesByName([string]$pattern, [string]$why) {
    """Deshabilita las reglas inbound-Allow con RemoteIP=Any del patrón.

    Las reglas ya restringidas (RemoteAddress ≠ Any, p.ej. LocalSubnet) se
    respetan: solo se cierran las que aceptan CUALQUIER remoto."""
    $rules = @(Get-InboundAllowRules $pattern)
    foreach ($r in $rules) {
        # Solo las que aceptan CUALQUIER remoto (las LocalSubnet se quedan)
        $af = $r | Get-NetFirewallAddressFilter -ErrorAction SilentlyContinue
        if ($af -and $af.RemoteAddress -and $af.RemoteAddress -ne 'Any' -and
            $af.RemoteAddress -ne 'Cualquiera' -and $af.RemoteAddress -ne '0.0.0.0/0') {
            continue
        }
        if ($PSCmdlet.ShouldProcess("$($r.DisplayName) [$why]", "deshabilitar")) {
            Disable-NetFirewallRule -InputObject $r -ErrorAction SilentlyContinue
            $script:disabled += $r.DisplayName
            Write-Host "  [off] $($r.DisplayName)  ($why)"
        }
    }
    if (-not $rules) { $script:missed += $pattern }
}

Write-Host "== 1/4 Simple TCP/IP Services (tcpsvcs) ==" -ForegroundColor Cyan
# tcpsvcs: servicios de depuración antiguos (echo 7, daytime 13, chargen 19,
# daytime UDP 13, discard 9, qotd 17) — superficie innecesaria.
$svc = Get-Service simptcp -ErrorAction SilentlyContinue
if ($svc -and $svc.Status -eq 'Running') {
    if ($PSCmdlet.ShouldProcess('simptcp', 'stop + disable')) {
        Stop-Service simptcp -Force -ErrorAction SilentlyContinue
        Set-Service simptcp -StartupType Disabled
        Write-Host "  [off] simptcp detenido y deshabilitado (echo/daytime/chargen)"
    }
} else { Write-Host "  ya está detenido/deshabilitado" }

# IIS (W3SVC): la app usa nginx en Docker; IIS solo servía la página por
# defecto en :80 y quedaba alcanzable desde la VPN.
$w3 = Get-Service W3SVC -ErrorAction SilentlyContinue
if ($w3 -and $w3.Status -eq 'Running') {
    if ($PSCmdlet.ShouldProcess('W3SVC', 'stop + disable')) {
        Stop-Service W3SVC -Force -ErrorAction SilentlyContinue
        Set-Service W3SVC -StartupType Disabled
        Write-Host "  [off] W3SVC (IIS) detenido y deshabilitado — libera :80"
    }
}

Write-Host "`n== 2/4 Docker Desktop Backend → solo $VPN_NET ==" -ForegroundColor Cyan
# Las reglas "Docker Desktop Backend" publican los puertos del compose; se
# restringen a la red de la VPN para que ni la LAN doméstica ni internet
# lleguen a 9443/8081/8080.
$dockerRules = Get-NetFirewallRule -DisplayName "Docker Desktop Backend" `
               -ErrorAction SilentlyContinue
foreach ($r in $dockerRules) {
    if ($PSCmdlet.ShouldProcess("$($r.DisplayName) RemoteIP=$VPN_NET", "restringir")) {
        try {
            Set-NetFirewallRule -InputObject $r -RemoteAddress $VPN_NET -ErrorAction Stop
            $script:restricted += $r.DisplayName
            Write-Host "  [~~] $($r.DisplayName): RemoteIP → $VPN_NET"
        } catch {
            # Son reglas especiales "defer to user" (Query User{...}.exe): no
            # admiten RemoteAddress. Se dejan en Any — son el mecanismo que
            # publica los puertos de la app (9443/8081/8080) y deben seguir
            # alcanzables desde 10.77.0.0/16.
            Write-Host "  [--] $($r.DisplayName): regla especial, se deja Any (publica la app)"
        }
    }
}

Write-Host "`n== 3/4 Deshabilitar reglas de servicios no usados ==" -ForegroundColor Cyan
# Patrones de DisplayName → motivo. Cubre IIS, WMS, SQL, Hyper-V, RDP, MSMQ,
# SoftEther SERVER, CDP/mdeserver (ver .DESCRIPTION).
$pairs = @(
    @('Servicios World Wide Web*',                    'IIS/HTTP.sys :80/:443'),
    @('Servicios de World Wide Web*',                 'IIS/HTTP.sys :443 (dup)'),
    @('WMS*',                                         'MultiPoint/WMS :8443/:3702'),
    @('SQL Server',                                   'SQL Server :1433/:1435'),
    @('Hyper-V*',                                     'Hyper-V remoto :2179/:6600/:135'),
    @('Escritorio remoto*',                           'RDP :3389/RdpSa'),
    @('*Message Queue Server*',                       'MSMQ mqsvc'),
    @('SoftEther VPN Server*',                        'SoftEther SERVER (no cliente)'),
    @('SoftEther VPN Server Manager',                 'SoftEther SERVER Manager'),
    @('SoftEther VPN Command-Line Admin Tool',        'vpncmd (client+server: no escucha inbound)'),
    @('Plataforma de dispositivos conectados (TCP de entrada)', 'CDP :5040'),
    @('Servidor de streaming de Transmitir en dispositivo*',    'mdeserver casting')
)
foreach ($p in $pairs) { Disable-RulesByName $p[0] $p[1] }

Write-Host "`n== 4/4 Delivery Optimization → LocalSubnet ==" -ForegroundColor Cyan
# Windows Update solo necesita la LAN; con Any cualquier cliente VPN podía
# usar este PC como fuente de actualizaciones.
Get-InboundAllowRules "Optimizaci*n de distribuci*n*" |
    ForEach-Object {
        if ($PSCmdlet.ShouldProcess("$($_.DisplayName) RemoteIP=LocalSubnet", "restringir")) {
            try {
                Set-NetFirewallRule -InputObject $_ -RemoteAddress LocalSubnet -ErrorAction Stop
                $script:restricted += $_.DisplayName
                Write-Host "  [~~] $($_.DisplayName): RemoteIP → LocalSubnet"
            } catch {
                Write-Host "  [--] $($_.DisplayName): no se pudo restringir ($($_.Exception.Message))"
            }
        }
    }

Write-Host "`n== Resumen ==" -ForegroundColor Cyan
Write-Host "  reglas deshabilitadas: $($disabled.Count)"
Write-Host "  reglas restringidas : $($restricted.Count)"
if ($missed) { Write-Host "  patrones sin reglas: $($missed -join ', ')" -ForegroundColor DarkYellow }
Write-Host "`nVerificación — puertos 0.0.0.0 que siguen escuchando:"
netstat -ano -p tcp | Select-String "LISTENING" |
    Where-Object { $_ -notmatch "127\.0\.0\.1|\[::1\]" } | ForEach-Object { $_.Line.Trim() }
Stop-Transcript | Out-Null
