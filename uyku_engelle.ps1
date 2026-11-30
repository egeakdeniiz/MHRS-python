# baslat.bat tarafindan kullanilir: site acikken bilgisayarin uykuya gecmesini engeller.
# Kalici hicbir Windows ayari degismez; pencere kapaninca her sey kendiliginden normale doner.
if ($args.Count -gt 0 -and $args[0] -eq '--kontrol') { exit 0 }

try {
    Add-Type -Namespace MHRS -Name Guc -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
    # ES_CONTINUOUS (0x80000000) + ES_SYSTEM_REQUIRED (0x1): ekran kararabilir, bilgisayar uyumaz
    [void][MHRS.Guc]::SetThreadExecutionState([uint32]2147483649)
    Write-Host 'Site acikken bilgisayar uykuya gecmeyecek (ekran kararabilir, sorun degil).'
} catch {
    Write-Host 'Uyku engellenemedi; site yine de normal calisiyor.'
}
Write-Host ''

# Gelen komutu (python manage.py runserver ...) ayni is parcaciginda calistir;
# komut bitince ya da pencere kapaninca uyku engeli de kalkar.
$komut = $args[0]
$geri = @()
if ($args.Count -gt 1) { $geri = $args[1..($args.Count - 1)] }
& $komut @geri
exit $LASTEXITCODE
