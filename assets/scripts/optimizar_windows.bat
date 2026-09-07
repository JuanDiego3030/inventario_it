<# :
@echo off
setlocal
:: Ensure we run as administrator
net session >nul 2>&1
if %errorLevel% NEQ 0 (
    powershell -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)
:: Start PowerShell bypassing execution policy and hiding console window via starting a new process if needed
:: Actually since we run as admin above, it starts a new cmd. We can just launch powershell.
powershell -WindowStyle Hidden -NoProfile -ExecutionPolicy Bypass -Command "iex ((Get-Content '%~f0' -Raw) -replace '(?s)^\<# :.*?\n# end batch\r?\n','')"
exit /b
# end batch
#>
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.SecurityProtocolType]::Tls12

$BASE_URL = "{{BASE_URL}}"
$USER_ID = "{{USER_ID}}"
$USER_EMPRESA = "{{USER_EMPRESA}}"
$ALMACENES_JSON_STR = @"
{{ALMACENES_LISTA}}
"@

if ($ALMACENES_JSON_STR -match "^\{\{") {
    $ALMACENES_JSON_STR = "[]"
}

$AlmacenesList = @()
try {
    $AlmacenesList = $ALMACENES_JSON_STR | ConvertFrom-Json
} catch {}

# --- Form Setup ---
$form = New-Object System.Windows.Forms.Form
$form.Text = "Optimizador y Mantenimiento"
$form.Size = New-Object System.Drawing.Size(450, 680)
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.BackColor = [System.Drawing.ColorTranslator]::FromHtml("#070d19")
$form.StartPosition = 'CenterScreen'

$lblTitle = New-Object System.Windows.Forms.Label
$lblTitle.Text = "Mantenimiento de PC"
$lblTitle.Font = New-Object System.Drawing.Font("Arial", 14, [System.Drawing.FontStyle]::Bold)
$lblTitle.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#f8fafc")
$lblTitle.BackColor = [System.Drawing.ColorTranslator]::FromHtml("#070d19")
$lblTitle.AutoSize = $true
$lblTitle.Location = New-Object System.Drawing.Point(125, 15)
$form.Controls.Add($lblTitle)

$panel = New-Object System.Windows.Forms.Panel
$panel.BackColor = [System.Drawing.ColorTranslator]::FromHtml("#0f1c34")
$panel.Size = New-Object System.Drawing.Size(390, 310)
$panel.Location = New-Object System.Drawing.Point(20, 50)
$form.Controls.Add($panel)

function Add-Field($label, $y, $defaultVal, $isPassword) {
    $lbl = New-Object System.Windows.Forms.Label
    $lbl.Text = $label
    $lbl.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#94a3b8")
    $lbl.Location = New-Object System.Drawing.Point(10, $y)
    $lbl.AutoSize = $true
    $panel.Controls.Add($lbl)

    $txt = New-Object System.Windows.Forms.TextBox
    $txt.Location = New-Object System.Drawing.Point(120, ($y - 2))
    $txt.Size = New-Object System.Drawing.Size(250, 25)
    $txt.BackColor = [System.Drawing.ColorTranslator]::FromHtml("#16284a")
    $txt.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#f8fafc")
    $txt.BorderStyle = 'FixedSingle'
    $txt.Text = $defaultVal
    if ($isPassword) { $txt.PasswordChar = '*' }
    $panel.Controls.Add($txt)
    return $txt
}

$txtUrl = Add-Field "URL Servidor:" 15 $BASE_URL $false
$txtNombre = Add-Field "Nombre Equipo:" 45 $env:COMPUTERNAME $false
$txtMarca = Add-Field "Marca:" 75 "" $false
$txtModelo = Add-Field "Modelo:" 105 "" $false
$txtSerie = Add-Field "Número Serie:" 135 "" $false
$txtAsignado = Add-Field "Asignado a:" 165 "" $false
$txtDepto = Add-Field "Departamento:" 195 "" $false

$lblAlmacen = New-Object System.Windows.Forms.Label
$lblAlmacen.Text = "Almacén / Sede:"
$lblAlmacen.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#94a3b8")
$lblAlmacen.Location = New-Object System.Drawing.Point(10, 225)
$lblAlmacen.AutoSize = $true
$panel.Controls.Add($lblAlmacen)

$cmbAlmacen = New-Object System.Windows.Forms.ComboBox
$cmbAlmacen.Location = New-Object System.Drawing.Point(120, 223)
$cmbAlmacen.Size = New-Object System.Drawing.Size(250, 25)
$cmbAlmacen.DropDownStyle = 'DropDownList'
$cmbAlmacen.BackColor = [System.Drawing.ColorTranslator]::FromHtml("#16284a")
$cmbAlmacen.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#f8fafc")
$cmbAlmacen.FlatStyle = 'Flat'
if ($null -ne $AlmacenesList) {
    foreach ($a in $AlmacenesList) {
        [void]$cmbAlmacen.Items.Add($a.nombre)
    }
}
if ($cmbAlmacen.Items.Count -gt 0) { $cmbAlmacen.SelectedIndex = 0 }
$panel.Controls.Add($cmbAlmacen)

$txtPin = Add-Field "PIN Seguridad:" 265 "" $true
$txtPin.Font = New-Object System.Drawing.Font("Arial", 9, [System.Drawing.FontStyle]::Bold)

$btnStart = New-Object System.Windows.Forms.Button
$btnStart.Text = "Iniciar Mantenimiento"
$btnStart.Location = New-Object System.Drawing.Point(125, 370)
$btnStart.Size = New-Object System.Drawing.Size(180, 35)
$btnStart.BackColor = [System.Drawing.ColorTranslator]::FromHtml("#2563eb")
$btnStart.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#ffffff")
$btnStart.FlatStyle = 'Flat'
$btnStart.FlatAppearance.BorderSize = 0
$btnStart.Font = New-Object System.Drawing.Font("Arial", 10, [System.Drawing.FontStyle]::Bold)
$form.Controls.Add($btnStart)

$lblStatus = New-Object System.Windows.Forms.Label
$lblStatus.Text = "Esperando iniciar..."
$lblStatus.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#06b6d4")
$lblStatus.BackColor = [System.Drawing.ColorTranslator]::FromHtml("#070d19")
$lblStatus.AutoSize = $true
$lblStatus.Location = New-Object System.Drawing.Point(150, 415)
$form.Controls.Add($lblStatus)

$txtLog = New-Object System.Windows.Forms.TextBox
$txtLog.Multiline = $true
$txtLog.ScrollBars = 'Vertical'
$txtLog.Location = New-Object System.Drawing.Point(20, 440)
$txtLog.Size = New-Object System.Drawing.Size(390, 130)
$txtLog.BackColor = [System.Drawing.ColorTranslator]::FromHtml("#0f1c34")
$txtLog.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#f8fafc")
$txtLog.ReadOnly = $true
$form.Controls.Add($txtLog)

$btnCopy = New-Object System.Windows.Forms.Button
$btnCopy.Text = "Copiar Log / Errores"
$btnCopy.Location = New-Object System.Drawing.Point(140, 580)
$btnCopy.Size = New-Object System.Drawing.Size(150, 30)
$btnCopy.BackColor = [System.Drawing.ColorTranslator]::FromHtml("#1d4ed8")
$btnCopy.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#ffffff")
$btnCopy.FlatStyle = 'Flat'
$btnCopy.FlatAppearance.BorderSize = 0
$form.Controls.Add($btnCopy)

function Write-Log($msg) {
    $txtLog.AppendText($msg + "`r`n")
    $txtLog.SelectionStart = $txtLog.Text.Length
    $txtLog.ScrollToCaret()
    $form.Refresh()
}

$btnCopy.Add_Click({
    if ($txtLog.Text) {
        [System.Windows.Forms.Clipboard]::SetText($txtLog.Text)
        [System.Windows.Forms.MessageBox]::Show("Registro copiado al portapapeles.", "Copiado")
    }
})

$btnStart.Add_Click({
    $pin = $txtPin.Text.Trim()
    $url = $txtUrl.Text.Trim()
    if (-not $pin) { [System.Windows.Forms.MessageBox]::Show("Debe ingresar el PIN.", "Aviso"); return }
    if (-not $url) { [System.Windows.Forms.MessageBox]::Show("Debe ingresar la URL del servidor.", "Aviso"); return }
    if (-not $url.EndsWith('/')) { $url += '/' }

    $btnStart.Enabled = $false
    $txtPin.Enabled = $false
    $txtUrl.Enabled = $false
    $txtNombre.Enabled = $false
    $txtMarca.Enabled = $false
    $txtModelo.Enabled = $false
    $txtSerie.Enabled = $false
    $txtAsignado.Enabled = $false
    $txtDepto.Enabled = $false
    $cmbAlmacen.Enabled = $false

    $lblStatus.Text = "Ejecutando limpieza..."
    $lblStatus.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#f97316")
    Write-Log "=== INICIANDO LIMPIEZA ==="
    
    [System.Windows.Forms.Application]::DoEvents()

    # Empty Temp
    $tempPaths = @($env:TEMP, "C:\Windows\Temp")
    foreach ($t in $tempPaths) {
        if (Test-Path $t) {
            $errs = 0
            $dels = 0
            Get-ChildItem -Path $t -Recurse -Force -ErrorAction SilentlyContinue | ForEach-Object {
                try {
                    Remove-Item $_.FullName -Recurse -Force -ErrorAction Stop
                    $dels++
                } catch { $errs++ }
            }
            Write-Log "Limpiado $t: $dels borrados, $errs omitidos."
        }
    }
    
    # Empty Recycle Bin
    try {
        Clear-RecycleBin -Force -ErrorAction Stop
        Write-Log "Papelera vaciada."
    } catch { Write-Log "Papelera ya vacía o no se pudo vaciar." }

    # Flush DNS
    try {
        ipconfig /flushdns | Out-Null
        Write-Log "Cache DNS liberada."
    } catch { Write-Log "No se pudo liberar DNS." }

    [System.Windows.Forms.Application]::DoEvents()
    $lblStatus.Text = "Recolectando datos del PC..."
    Write-Log "=== RECOLECTANDO DATOS ==="

    $sysInfo = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
    $ramTotal = 0
    $ramDisp = 0
    if ($sysInfo) {
        $ramTotal = [math]::Round($sysInfo.TotalVisibleMemorySize / 1024 / 1024, 2)
        $ramDisp = [math]::Round($sysInfo.FreePhysicalMemory / 1024 / 1024, 2)
    }
    
    $cpu = Get-CimInstance Win32_Processor -ErrorAction SilentlyContinue | Select-Object -First 1
    $cpuName = if ($cpu) { $cpu.Name } else { "N/D" }
    
    $anydeskId = "No encontrado"
    $adPaths = @("C:\Program Files (x86)\AnyDesk\AnyDesk.exe", "C:\Program Files\AnyDesk\AnyDesk.exe")
    foreach ($p in $adPaths) {
        if (Test-Path $p) {
            try { $anydeskId = & $p --get-id; break } catch {}
        }
    }

    $ipLocal = "127.0.0.1"
    try {
        $socket = New-Object System.Net.Sockets.Socket([System.Net.Sockets.AddressFamily]::InterNetwork, [System.Net.Sockets.SocketType]::Dgram, [System.Net.Sockets.ProtocolType]::Udp)
        $socket.Connect("8.8.8.8", 80)
        $ipLocal = $socket.LocalEndPoint.Address.ToString()
        $socket.Close()
    } catch {
        # Fallback to ipconfig parse like we did in python
        try {
            $ipconfigOut = ipconfig
            foreach ($line in $ipconfigOut) {
                if ($line -match "IPv4.*:\s*([0-9\.]+)") {
                    $ipLocal = $matches[1]
                    break
                }
            }
        } catch {}
    }

    $discos = @()
    try {
        Get-Volume -ErrorAction SilentlyContinue | Where-Object DriveLetter -ne $null | ForEach-Object {
            $tot = [math]::Round($_.Size / 1GB, 2)
            $fre = [math]::Round($_.SizeRemaining / 1GB, 2)
            $discos += "$($_.DriveLetter): Total ${tot}GB | Libre ${fre}GB"
        }
    } catch { $discos += "Ninguno" }

    $reporte = "Usuario PC: $($env:USERNAME)`n"
    $reporte += "Nombre PC: $($env:COMPUTERNAME)`n"
    if ($sysInfo) {
        $reporte += "Sistema: $($sysInfo.Caption) $($sysInfo.Version)`n"
    } else {
        $reporte += "Sistema: N/D`n"
    }
    $reporte += "AnyDesk ID: $anydeskId`n"
    $reporte += "IP Local: $ipLocal`n"
    $reporte += "CPU: $cpuName`n"
    $reporte += "RAM: Total ${ramTotal}GB / Disp ${ramDisp}GB`n"
    $reporte += "Discos:`n" + ($discos -join "`n")

    Write-Log "Datos recolectados. Enviando reporte..."
    $lblStatus.Text = "Enviando datos al servidor..."
    [System.Windows.Forms.Application]::DoEvents()

    $almacen_id = ""
    if ($null -ne $AlmacenesList -and $cmbAlmacen.SelectedIndex -ge 0 -and $cmbAlmacen.SelectedIndex -lt $AlmacenesList.Length) {
        $almacen_id = $AlmacenesList[$cmbAlmacen.SelectedIndex].id
    }

    $payload = @{
        pin = $pin
        user_id = $USER_ID
        empresa = $USER_EMPRESA
        almacen_id = $almacen_id
        notas = $reporte
        ip_local = $ipLocal
        anydesk_id = $anydeskId
        nombre_equipo = if ($txtNombre.Text) { $txtNombre.Text } else { $env:COMPUTERNAME }
        marca = $txtMarca.Text
        modelo = $txtModelo.Text
        numero_serie = $txtSerie.Text
        asignado_a = $txtAsignado.Text
        departamento = $txtDepto.Text
        procesador = $cpuName
        ram = "${ramTotal}GB"
        disco = ($discos -join " | ")
    }
    
    $jsonPayload = $payload | ConvertTo-Json

    try {
        $response = Invoke-WebRequest -Uri "${url}api/mantenimiento/registrar/" -Method Post -Body $jsonPayload -ContentType "application/json" -UseBasicParsing -ErrorAction Stop
        $resObj = $response.Content | ConvertFrom-Json
        if ($resObj.status -eq 'success') {
            Write-Log "¡Mantenimiento registrado con éxito!"
            $lblStatus.Text = "Finalizado exitosamente"
            $lblStatus.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#22c55e")
            [System.Windows.Forms.MessageBox]::Show("Mantenimiento completado y registrado.", "Éxito")
        } else {
            $err = if ($resObj.message) { $resObj.message } else { "Error desconocido" }
            Write-Log "Error del servidor: $err"
            $lblStatus.Text = "Error al registrar"
            $lblStatus.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#ef4444")
            [System.Windows.Forms.MessageBox]::Show($err, "Error")
        }
    } catch {
        $msg = $_.Exception.Message
        
        # Try to parse response content for custom error
        if ($_.ErrorDetails) { 
            $msg = $_.ErrorDetails.Message 
        } elseif ($_.Exception.Response) {
            $stream = $_.Exception.Response.GetResponseStream()
            $reader = New-Object System.IO.StreamReader($stream)
            $errBody = $reader.ReadToEnd()
            try {
                $errObj = $errBody | ConvertFrom-Json
                if ($errObj.message) { $msg = $errObj.message }
            } catch {}
        }
        
        Write-Log "Error HTTP: $msg"
        $lblStatus.Text = "Error de conexión"
        $lblStatus.ForeColor = [System.Drawing.ColorTranslator]::FromHtml("#ef4444")
        [System.Windows.Forms.MessageBox]::Show("Fallo la conexion con el servidor.`n$msg", "Error")
    }

    $btnStart.Enabled = $true
    $txtPin.Enabled = $true
    $txtUrl.Enabled = $true
    $txtNombre.Enabled = $true
    $txtMarca.Enabled = $true
    $txtModelo.Enabled = $true
    $txtSerie.Enabled = $true
    $txtAsignado.Enabled = $true
    $txtDepto.Enabled = $true
    $cmbAlmacen.Enabled = $true
})

$form.ShowDialog() | Out-Null
