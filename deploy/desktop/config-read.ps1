# Optional Windows configuration values may be absent; access errors must still stop the operation.
function Read-OptionalConfig {
    param([string]$Path,[string]$Name)
    if(-not (Test-Path -LiteralPath $Path -ErrorAction Stop)) {return $null}
    $properties=Get-ItemProperty -LiteralPath $Path -ErrorAction Stop
    $property=$properties.PSObject.Properties[$Name]
    if($null -ne $property) {return $property.Value}
    return $null
}
