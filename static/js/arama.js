// İl -> ilçe -> hastane -> klinik -> hekim bağımlı açılır listeleri (REST API üzerinden)
(function () {
  const $ = (ad) => document.getElementById("id_" + ad);
  const il = $("il"), ilce = $("ilce"), hastane = $("hastane"), klinik = $("klinik"), hekim = $("hekim");
  if (!klinik) return;

  async function doldur(sec, url, bosEtiket, etiketFn) {
    if (!sec) return;
    const onceki = sec.value;
    const yanit = await fetch(url, { credentials: "same-origin" });
    if (!yanit.ok) return;
    const veri = await yanit.json();
    sec.innerHTML = "";
    sec.add(new Option(bosEtiket, ""));
    veri.forEach((x) => sec.add(new Option(etiketFn(x), x.id)));
    if ([...sec.options].some((o) => o.value === onceki)) sec.value = onceki;
  }
  const q = (o) => new URLSearchParams(Object.entries(o).filter(([, v]) => v)).toString();

  function ilceleri() { return doldur(ilce, "/api/ilceler/?" + q({ il: il && il.value }), "Tüm ilçeler", (x) => x.ad); }
  function hastaneleri() {
    return doldur(hastane, "/api/hastaneler/?" + q({ il: il && il.value, ilce: ilce && ilce.value, klinik: klinik.value }),
      "Hastane seçiniz", (x) => x.ad + " (" + x.ilce_adi + ")");
  }
  function hekimleri() {
    return doldur(hekim, "/api/hekimler/?" + q({ hastane: hastane && hastane.value, klinik: klinik.value }),
      "Hekim seçiniz", (x) => x.ad_soyad);
  }
  il && il.addEventListener("change", async () => { await ilceleri(); await hastaneleri(); await hekimleri(); });
  ilce && ilce.addEventListener("change", async () => { await hastaneleri(); await hekimleri(); });
  klinik.addEventListener("change", async () => { await hastaneleri(); await hekimleri(); });
  hastane && hastane.addEventListener("change", hekimleri);
})();
