from itertools import combinations

def dostupni_na_smenu(nemocnice,smena):
    dostupni_lekari = []
    for lekar in nemocnice.lekari:
        if lekar.je_dostupny(smena):
            dostupni_lekari.append(lekar.jmeno)
    return dostupni_lekari

def vytvor_historii(nemocnice, pref):
    historie = {}
    for lekar in nemocnice.lekari:
        historie[lekar.jmeno] = []

    for cislo_dne, typ_smeny, tym in pref:
        for jmeno_lekare in tym:
            historie[jmeno_lekare].append((cislo_dne, typ_smeny))
    return historie

def spocitej_preference(nemocnice, rozpis):
    preference = 0

    for cislo_dne, typ_smeny, tym in rozpis:
        for jmeno_lekare in tym:
            lekar = nemocnice.najdi_lekare(jmeno_lekare)

            if lekar.preferovana_smena == typ_smeny:
                preference += 1

    return preference

def kontrola_kvalifikace(nemocnice, tym):
    for kvalifikace, min_pocet in nemocnice.povinne_kvalifikace.items():
        pocet = 0
        for jmeno_lekare in tym:
            lekar = nemocnice.najdi_lekare(jmeno_lekare)
            if kvalifikace in lekar.kvalifikace:
                pocet = pocet + 1
        if pocet < min_pocet:
            return False
    return True


def kontrola_dvojic(nemocnice, smena, tym):
    for dvojice in nemocnice.zakazane_dvojice:
        if dvojice.plati_pro_den(smena.je_vikend):
            if dvojice.prvni_lekar in tym and dvojice.druhy_lekar in tym:
                return False
    return True

def kontrola_partnera(nemocnice, tym):
    for jmeno_lekare in tym:
        lekar = nemocnice.najdi_lekare(jmeno_lekare)
        if len(lekar.musi_slouzit_s_nekym_z) > 0:
            ma_partnera = False
            for partner in lekar.musi_slouzit_s_nekym_z:
                if partner in tym:
                    ma_partnera = True
                    break
            if not ma_partnera:
                return False
    return True

def tym_je_platny(nemocnice, smena, tym):
    if smena.potrebny_pocet_lekaru == 0:
        return True

    if not kontrola_kvalifikace(nemocnice, tym):
        return False

    if not kontrola_dvojic(nemocnice, smena, tym):
        return False

    if not kontrola_partnera(nemocnice, tym):
        return False

    return True


def platne_tymy(nemocnice, smena, dostupni, historie):
    muzou = []
    for jmeno_lekare in dostupni:
        lekar = nemocnice.najdi_lekare(jmeno_lekare)
        odpracovane = historie[jmeno_lekare]
        if lekar.muze_nastoupit_na_smenu(smena, odpracovane, nemocnice.max_smen_za_den, nemocnice.zakaz_denni_po_nocni):
            muzou.append(lekar.jmeno)

    for tym in combinations(muzou, smena.potrebny_pocet_lekaru):
        if tym_je_platny(nemocnice, smena, tym):
            yield tym

def lze_dohnat_minima(nemocnice, smena, historie):
    if smena.typ_smeny != "noc":
        return True

    zbyva_dnu_celkem = nemocnice.pocet_dnu - smena.cislo_dne
    konec_tydne = min(nemocnice.pocet_dnu, smena.cislo_tydne * 7)
    zbyva_dnu_v_tydnu = konec_tydne - smena.cislo_dne

    for lekar in nemocnice.lekari:
        odpracovane = historie[lekar.jmeno]

        if lekar.min_smen_celkem is not None:
            if len(odpracovane) + (zbyva_dnu_celkem * nemocnice.max_smen_za_den) < lekar.min_smen_celkem:
                return False

        if lekar.min_smen_za_tyden is not None or lekar.min_dennich_smen_za_tyden is not None:
            smen_v_tydnu = 0
            dennich_v_tydnu = 0
            for den, typ in odpracovane:
                tyden = (den - 1) // 7 + 1
                if tyden == smena.cislo_tydne:
                    smen_v_tydnu += 1
                    if typ == "den":
                        dennich_v_tydnu += 1

            if lekar.min_smen_za_tyden is not None:
                if smen_v_tydnu + (zbyva_dnu_v_tydnu * nemocnice.max_smen_za_den) < lekar.min_smen_za_tyden:
                    return False

            if lekar.min_dennich_smen_za_tyden is not None:
                if dennich_v_tydnu + zbyva_dnu_v_tydnu < lekar.min_dennich_smen_za_tyden:
                    return False

    return True

def kontrola_proveditelnosti(nemocnice):
    chyby = []
    smeny = nemocnice.vytvor_smeny()
    for smena in smeny:
        dostupni = dostupni_na_smenu(nemocnice, smena)
        if len(dostupni) < smena.potrebny_pocet_lekaru:
            chyby.append(f"Chyba: Na směnu {smena.cislo_dne}, {smena.den_v_tydnu}, {smena.typ_smeny} není dostupný počet lékařů.")

    for kvalifikace, min_pocet in nemocnice.povinne_kvalifikace.items():
        pocet = 0
        for lekar in nemocnice.lekari:
            if kvalifikace in lekar.kvalifikace:
                pocet += 1
        if pocet < min_pocet:
            chyby.append(f"Nedostatek lékařů s kvalifikací {kvalifikace}: potřeba {min_pocet}, celkem {pocet}.")

    for lekar in nemocnice.lekari:
        if lekar.min_smen_celkem is not None:
            if lekar.min_smen_celkem > nemocnice.pocet_dnu * nemocnice.max_smen_za_den:
                chyby.append(f"Lékař {lekar.jmeno} nedokáže splnit tolik směn.")

    return chyby