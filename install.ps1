# Link the skills in this repo into each agent's personal skills directory.
# Uses junctions, so no administrator rights are needed.
# Safe to re-run: only junctions pointing into this repo are ever removed.
# Keep this file ASCII: PowerShell 5.1 misreads UTF-8 without a BOM.
param(
    [switch]$DryRun  # show what would change
)
$ErrorActionPreference = 'Stop'

$src = Join-Path $PSScriptRoot 'skills'
$script:problems = $false

# Read the whole manifest first, so a typo stops the run before any change.
$scopes = @{}
foreach ($line in Get-Content -LiteralPath (Join-Path $PSScriptRoot 'targets.txt') -Encoding UTF8) {
    $line = $line.Trim()
    if (-not $line -or $line.StartsWith('#')) { continue }
    $parts = @($line -split '\s+')
    if ($parts.Count -ne 2 -or $parts[1] -cnotin 'claude', 'agents') { throw "targets.txt: bad line: $line" }
    if (-not (Test-Path -LiteralPath (Join-Path $src "$($parts[0])\SKILL.md"))) { throw "targets.txt: no such skill: $($parts[0])" }
    $scopes[$parts[0]] = $parts[1]
}

function Test-Wanted($Name, $Group) {
    -not $scopes.ContainsKey($Name) -or $scopes[$Name] -eq $Group
}

function Get-LinkTarget($Item) {
    if ($Item.LinkType) { [string]@($Item.Target)[0] } else { '' }
}

function Install-Into($Dir, $Group) {
    Write-Output $Dir

    # Remove our junctions whose skill was deleted, renamed or re-scoped.
    if (Test-Path -LiteralPath $Dir) {
        foreach ($item in @(Get-ChildItem -LiteralPath $Dir -Force)) {
            $target = Get-LinkTarget $item
            if (-not $target.StartsWith("$src\", [StringComparison]::OrdinalIgnoreCase)) { continue }
            $name = $target.Substring($src.Length + 1)
            if ($name -ne $item.Name -or -not (Test-Path -LiteralPath (Join-Path $src "$name\SKILL.md")) -or -not (Test-Wanted $name $Group)) {
                Write-Output "  remove  $($item.Name)"
                # Non-recursive delete: removes the junction, never its target.
                if (-not $DryRun) { [IO.Directory]::Delete($item.FullName, $false) }
            }
        }
    } elseif (-not $DryRun) {
        New-Item -ItemType Directory -Path $Dir | Out-Null
    }

    foreach ($skill in Get-ChildItem -LiteralPath $src -Directory) {
        $name = $skill.Name
        if (-not (Test-Path -LiteralPath (Join-Path $skill.FullName 'SKILL.md')) -or -not (Test-Wanted $name $Group)) { continue }
        $link = Join-Path $Dir $name
        $item = Get-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue
        if ($item -and (Get-LinkTarget $item) -eq $skill.FullName) {
            Write-Output "  ok      $name"
        } elseif ($item) {
            Write-Output "  SKIP    $name (already exists, not from this repo)"
            $script:problems = $true
        } else {
            Write-Output "  link    $name"
            if (-not $DryRun) { New-Item -ItemType Junction -Path $link -Target $skill.FullName | Out-Null }
        }
    }
}

Install-Into (Join-Path $env:USERPROFILE '.claude\skills') 'claude'
Install-Into (Join-Path $env:USERPROFILE '.agents\skills') 'agents'

if ($script:problems) {
    Write-Output 'Some skills were skipped. Compare them with this repo, move them away, then re-run.'
    exit 1
}
