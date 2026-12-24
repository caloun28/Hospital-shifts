import json

from models import ChybaKonfigurace, Lekar, Nemocnice, OmezeniSmen, ZakazanaDvojice

PLATNE_SMENY = {"den", "noc"}
PLATNE_KDY = {"vzdy", "vsedni", "vikend"}


def nacti_json_soubor(cesta_k_souboru):
    try:
        with open(cesta_k_souboru, "r", encoding="utf-8") as soubor:
            return json.load(soubor)
    except OSError as chyba:
        raise ChybaKonfigurace(f"Nepodařilo se otevřít soubor '{cesta_k_souboru}': {chyba}")
    except json.JSONDecodeError as chyba:
        raise ChybaKonfigurace(f"Chyba v JSON syntaxi ({cesta_k_souboru}): {chyba}")


def zkontroluj_rozsah(minimum, maximum, popis, jmeno_lekare):
    if minimum is not None and minimum < 0:
        raise ChybaKonfigurace(f"Lékař {jmeno_lekare}: minimum u '{popis}' nesmí být záporné.")
    if maximum is not None and maximum < 0:
        raise ChybaKonfigurace(f"Lékař {jmeno_lekare}: maximum u '{popis}' nesmí být záporné.")
    if minimum is not None and maximum is not None and minimum > maximum:
        raise ChybaKonfigurace(f"Lékař {jmeno_lekare}: minimum u '{popis}' je větší než maximum.")


def nacti_omezeni_smen(seznam_omezeni, jmeno_lekare):
    vysledek = []
    for polozka in seznam_omezeni:
        if "od" not in polozka or "do" not in polozka or "smeny" not in polozka:
            raise ChybaKonfigurace(f"Lékař {jmeno_lekare}: v omezeni_smen chybí 'od', 'do' nebo 'smeny'.")

        od_dne = polozka["od"]
        do_dne = polozka["do"]
        povolene_smeny = set(polozka["smeny"])

        if od_dne < 1 or do_dne < od_dne:
            raise ChybaKonfigurace(f"Lékař {jmeno_lekare}: neplatný rozsah dnů v omezeni_smen.")
        if len(povolene_smeny) == 0 or not povolene_smeny.issubset(PLATNE_SMENY):
            raise ChybaKonfigurace(f"Lékař {jmeno_lekare}: neplatné směny v omezeni_smen.")

        omezeni = OmezeniSmen(od_dne, do_dne, povolene_smeny)
        vysledek.append(omezeni)
    return vysledek


def nacti_lekare(data):
    seznam_dat_lekaru = data.get("lekari", [])
    if len(seznam_dat_lekaru) == 0:
        raise ChybaKonfigurace("V konfiguraci není žádný lékař.")

    lekari = []
    vsechna_jmena = set()

    for data_lekare in seznam_dat_lekaru:
        jmeno = data_lekare.get("jmeno", "").strip()
        if jmeno == "" or jmeno in vsechna_jmena:
            raise ChybaKonfigurace(f"Neplatné nebo duplicitní jméno lékaře: '{jmeno}'.")
        vsechna_jmena.add(jmeno)

        povolene_smeny = set(data_lekare.get("povolene_smeny", ["den", "noc"]))
        if len(povolene_smeny) == 0 or not povolene_smeny.issubset(PLATNE_SMENY):
            raise ChybaKonfigurace(f"Lékař {jmeno}: neplatná hodnota v povolene_smeny.")

        volne_dny_v_tydnu = data_lekare.get("volno_dny_v_tydnu", [])
        for den_v_tydnu in volne_dny_v_tydnu:
            if den_v_tydnu < 0 or den_v_tydnu > 6:
                raise ChybaKonfigurace(f"Lékař {jmeno}: volno_dny_v_tydnu musí obsahovat čísla 0 až 6.")

        preferovana_smena = data_lekare.get("preferuje")
        if preferovana_smena is not None and preferovana_smena not in PLATNE_SMENY:
            raise ChybaKonfigurace(f"Lékař {jmeno}: neplatná preference '{preferovana_smena}'.")

        min_smen_celkem = data_lekare.get("min_celkem")
        max_smen_celkem = data_lekare.get("max_celkem")
        min_smen_za_tyden = data_lekare.get("min_tyden")
        max_smen_za_tyden = data_lekare.get("max_tyden")

        zkontroluj_rozsah(min_smen_celkem, max_smen_celkem, "celkem", jmeno)
        zkontroluj_rozsah(min_smen_za_tyden, max_smen_za_tyden, "tyden", jmeno)

        casova_omezeni = nacti_omezeni_smen(data_lekare.get("omezeni_smen", []), jmeno)

        lekar = Lekar(jmeno, data_lekare.get("kvalifikace"), povolene_smeny, data_lekare.get("volno_dny"), volne_dny_v_tydnu, data_lekare.get("vyjimky_dny"), casova_omezeni, min_smen_celkem, max_smen_celkem, min_smen_za_tyden, max_smen_za_tyden, data_lekare.get("min_dennich_tyden"), data_lekare.get("max_dnu_po_sobe"), data_lekare.get("bez_dvou_nocnich", False), data_lekare.get("jen_s_nekym_z"), preferovana_smena)
        lekari.append(lekar)

    return lekari, vsechna_jmena


def zkontroluj_partnery(lekari, vsechna_jmena):
    for lekar in lekari:
        for partner in lekar.musi_slouzit_s_nekym_z:
            if partner not in vsechna_jmena:
                raise ChybaKonfigurace(f"Lékař {lekar.jmeno}: neznámý partner '{partner}'.")


def nacti_zakazane_dvojice(data, vsechna_jmena):
    zakazane_dvojice = []
    for data_dvojice in data.get("zakazane_dvojice", []):
        dvojice = data_dvojice.get("lekari", [])
        if len(dvojice) != 2 or dvojice[0] not in vsechna_jmena or dvojice[1] not in vsechna_jmena:
            raise ChybaKonfigurace(f"Neplatná zakázaná dvojice: {dvojice}.")

        kdy_plati = data_dvojice.get("kdy", "vzdy")
        if kdy_plati not in PLATNE_KDY:
            raise ChybaKonfigurace(f"Neplatná hodnota 'kdy' v zakázané dvojici: {kdy_plati}.")

        zakazana = ZakazanaDvojice(dvojice[0], dvojice[1], kdy_plati)
        zakazane_dvojice.append(zakazana)
    return zakazane_dvojice


def vytvor_nemocnici(data, cesta_k_souboru, lekari, zakazane_dvojice):
    nazev = data.get("nazev", cesta_k_souboru)
    pocet_dnu = data.get("dny", 0)
    prvni_den_v_tydnu = data.get("prvni_den", 0)
    pocet_lekaru_den = data.get("den_lidi", 1)
    pocet_lekaru_noc = data.get("noc_lidi", 1)
    pocet_lekaru_vikend_den = data.get("vikend_den_lidi", pocet_lekaru_den)
    pocet_lekaru_vikend_noc = data.get("vikend_noc_lidi", pocet_lekaru_noc)
    max_smen_za_den = data.get("max_smen_za_den", 1)
    zakaz_denni_po_nocni = data.get("bez_denni_po_nocni", False)
    povinne_kvalifikace = data.get("povinne_kvalifikace", {})

    if pocet_dnu < 1:
        raise ChybaKonfigurace("Počet dnů musí být alespoň 1.")
    if prvni_den_v_tydnu < 0 or prvni_den_v_tydnu > 6:
        raise ChybaKonfigurace("prvni_den musí být číslo 0 (Po) až 6 (Ne).")
    if max_smen_za_den < 1:
        raise ChybaKonfigurace("max_smen_za_den musí být alespoň 1.")

    for nazev_pole, hodnota in (("den_lidi", pocet_lekaru_den), ("noc_lidi", pocet_lekaru_noc), ("vikend_den_lidi", pocet_lekaru_vikend_den), ("vikend_noc_lidi", pocet_lekaru_vikend_noc)):
        if hodnota < 0:
            raise ChybaKonfigurace(f"Hodnota '{nazev_pole}' nesmí být záporná.")

    return Nemocnice(nazev, pocet_dnu, prvni_den_v_tydnu, pocet_lekaru_den, pocet_lekaru_noc, pocet_lekaru_vikend_den, pocet_lekaru_vikend_noc, max_smen_za_den, zakaz_denni_po_nocni, povinne_kvalifikace, zakazane_dvojice, lekari)


def nacti_konfiguraci(cesta_k_souboru):
    data = nacti_json_soubor(cesta_k_souboru)
    lekari, vsechna_jmena = nacti_lekare(data)
    zkontroluj_partnery(lekari, vsechna_jmena)
    zakazane_dvojice = nacti_zakazane_dvojice(data, vsechna_jmena)
    return vytvor_nemocnici(data, cesta_k_souboru, lekari, zakazane_dvojice)