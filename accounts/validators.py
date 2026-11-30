import random

from django.core.exceptions import ValidationError


def tc_kimlik_gecerli_mi(tc: str) -> bool:
    """T.C. Kimlik No algoritma kontrolü (11 hane, ilk hane 0 değil, iki kontrol hanesi)."""
    if not tc or len(tc) != 11 or not tc.isdigit() or tc[0] == "0":
        return False
    d = [int(c) for c in tc]
    tek = d[0] + d[2] + d[4] + d[6] + d[8]
    cift = d[1] + d[3] + d[5] + d[7]
    if ((tek * 7) - cift) % 10 != d[9]:
        return False
    if sum(d[:10]) % 10 != d[10]:
        return False
    return True


def tc_kimlik_dogrula(value):
    if not tc_kimlik_gecerli_mi(value):
        raise ValidationError("Geçerli bir T.C. Kimlik Numarası giriniz.")


def sentetik_tc_uret(rng: random.Random | None = None) -> str:
    """Test verisi için algoritmaya uygun (gerçek kişiye ait olmayan) numara üretir."""
    rng = rng or random.Random()
    d = [rng.randint(1, 9)] + [rng.randint(0, 9) for _ in range(8)]
    tek = d[0] + d[2] + d[4] + d[6] + d[8]
    cift = d[1] + d[3] + d[5] + d[7]
    d.append(((tek * 7) - cift) % 10)
    d.append(sum(d) % 10)
    return "".join(str(x) for x in d)
