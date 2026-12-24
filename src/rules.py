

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
