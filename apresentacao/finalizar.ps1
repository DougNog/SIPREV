# Acabamento da apresentacao gerada por gerar_apresentacao.js: degrades, brilho,
# animacoes de entrada e transicoes. Precisa do PowerPoint instalado (automacao COM).
# Uso: powershell -ExecutionPolicy Bypass -File finalizar.ps1 [caminho.pptx]
#
# Nome das formas: "aNN_efeito_id[_tag]".
#  - NN: ordem de entrada no slide (mesmo NN = entram juntas, em cascata sem clique).
#  - tag: card (degrade azulado de cima para baixo), glow (brilho da propria cor), gradtext (texto em degrade).
param([string]$Arquivo = (Join-Path $PSScriptRoot 'SIPREV_apresentacao.pptx'))

$ErrorActionPreference = 'Stop'
$Arquivo = (Resolve-Path $Arquivo).Path

# Valores dos enums do PowerPoint (MsoAnimEffect, MsoAnimDirection, MsoAnimateByLevel, PpEntryEffect)
$EF = @{ fade = 10; float = 39; zoom = 48; wipe = 22; wipeD = 22; chart = 22 }
$DIR = @{ wipe = 4; wipeD = 1; chart = 3 }        # da esquerda, de cima, de baixo
$DUR = @{ fade = 0.5; float = 0.6; zoom = 0.45; wipe = 0.6; wipeD = 0.9; chart = 0.5 }
$WITH_PREVIOUS = 2
$CHART_BY_CATEGORY = 8
$FADE_SMOOTHLY = 3849
$GRADIENT_HORIZONTAL = 1   # faixas horizontais: cor 1 em cima, cor 2 embaixo
$INICIO = 0.25   # segundos depois da transicao
$PASSO = 0.3     # intervalo entre um grupo e o proximo

# Cores no COM sao inteiros BGR
function ConvertTo-Bgr([string]$hex) { [Convert]::ToInt32($hex.Substring(4, 2) + $hex.Substring(2, 2) + $hex.Substring(0, 2), 16) }
function Get-Mistura([int]$bgr, [int]$outra, [double]$t) {
    $r = 0; for ($k = 0; $k -lt 3; $k++) {
        $a = ($bgr -shr (8 * $k)) -band 255; $b = ($outra -shr (8 * $k)) -band 255
        $r = $r -bor ([int][Math]::Round($a + ($b - $a) * $t) -shl (8 * $k))
    }; $r
}
$AZUL = ConvertTo-Bgr '3B82F6'

function Set-Acabamento($sh, [string]$tag) {
    switch ($tag) {
        'card' {
            # reflexo azulado no topo, cor original embaixo
            $base = $sh.Fill.ForeColor.RGB
            $sh.Fill.TwoColorGradient($GRADIENT_HORIZONTAL, 1)
            $sh.Fill.ForeColor.RGB = Get-Mistura $base $AZUL 0.12
            $sh.Fill.BackColor.RGB = $base
        }
        'glow' {
            if ($sh.Fill.Visible -and $sh.Fill.Transparency -lt 0.5) {
                $sh.Glow.Color.RGB = $sh.Fill.ForeColor.RGB; $sh.Glow.Radius = 9; $sh.Glow.Transparency = 0.6
            } else {
                $f = $sh.TextFrame2.TextRange.Font
                $f.Glow.Color.RGB = $f.Fill.ForeColor.RGB; $f.Glow.Radius = 14; $f.Glow.Transparency = 0.7
            }
        }
        'gradtext' {
            $fill = $sh.TextFrame2.TextRange.Font.Fill
            $fill.TwoColorGradient($GRADIENT_HORIZONTAL, 1)
            $fill.ForeColor.RGB = ConvertTo-Bgr 'FFFFFF'
            $fill.BackColor.RGB = ConvertTo-Bgr '8DB4FA'
        }
        default { throw "Tag desconhecida '$tag' em $($sh.Name)" }
    }
}

$app = New-Object -ComObject PowerPoint.Application
try {
    $p = $app.Presentations.Open($Arquivo, $false, $false, $false)
    $total = 0
    foreach ($s in $p.Slides) {
        $s.SlideShowTransition.EntryEffect = $FADE_SMOOTHLY
        $s.SlideShowTransition.Duration = 0.7

        $seq = $s.TimeLine.MainSequence
        while ($seq.Count -gt 0) { $seq.Item(1).Delete() }   # permite rodar de novo sem duplicar

        $formas = foreach ($sh in $s.Shapes) {
            if ($sh.Name -match '^a(\d+)_([A-Za-z]+)_(\d+)(?:_([a-z]+))?$') {
                [pscustomobject]@{ Shape = $sh; Grupo = [int]$Matches[1]; Efeito = $Matches[2]; Ordem = [int]$Matches[3]; Tag = $Matches[4] }
            }
        }
        foreach ($f in $formas) { if ($f.Tag) { Set-Acabamento $f.Shape $f.Tag } }

        $grupos = $formas | Group-Object Grupo | Sort-Object { [int]$_.Name }
        $rank = 0
        foreach ($g in $grupos) {
            $atraso = $INICIO + $rank * $PASSO
            foreach ($f in ($g.Group | Sort-Object Ordem)) {
                if (-not $EF.ContainsKey($f.Efeito)) { throw "Efeito desconhecido '$($f.Efeito)' em $($f.Shape.Name) (slide $($s.SlideIndex))" }
                # grafico: tenta uma barra de cada vez (o PowerPoint cria um efeito por categoria)
                $nivel = if ($f.Efeito -eq 'chart') { $CHART_BY_CATEGORY } else { 0 }
                $antes = $seq.Count
                try { $null = $seq.AddEffect($f.Shape, $EF[$f.Efeito], $nivel, $WITH_PREVIOUS) }
                catch { $null = $seq.AddEffect($f.Shape, $EF[$f.Efeito], 0, $WITH_PREVIOUS) }  # sem build por categoria: o grafico entra inteiro
                for ($i = $antes + 1; $i -le $seq.Count; $i++) {
                    $e = $seq.Item($i)
                    if ($DIR.ContainsKey($f.Efeito)) { $e.EffectParameters.Direction = $DIR[$f.Efeito] }
                    $e.Timing.Duration = $DUR[$f.Efeito]
                    if ($i -eq $antes + 1) { $e.Timing.TriggerDelayTime = $atraso }
                }
                $total++
            }
            $rank++
        }
    }
    $nSlides = $p.Slides.Count
    $p.Save()
    $p.Close()
    Write-Output "Acabamento e animacoes aplicados: $total formas em $nSlides slides -> $Arquivo"
}
finally {
    $app.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
