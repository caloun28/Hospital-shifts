import os
import queue
from rules import dostupni_na_smenu, vytvor_historii, platne_tymy, lze_dohnat_minima, spocitej_preference


def vytvor_ukoly(nemocnice):
    smeny = nemocnice.vytvor_smeny()
    dostupni = dostupni_na_smenu(nemocnice, smeny[0])
    historie = vytvor_historii(nemocnice, [])
    return list(platne_tymy(nemocnice, smeny[0], dostupni, historie))


def pracovnik(id_p, nemocnice, limit, ukoly, vysledky, bezi, stop, pocet_reseni, zamek):
    pid = os.getpid()
    smeny = nemocnice.vytvor_smeny()

    dostupni_pro_smeny = []
    for smena in smeny:
        dostupni_pro_smeny.append(dostupni_na_smenu(nemocnice, smena))

    projito = {"pocet": 0}

    while not stop.is_set():
        try:
            tym = ukoly.get(timeout=0.2)
        except queue.Empty:
            continue

        if tym is None:
            break

        rozpis = [(smeny[0].cislo_dne, smeny[0].typ_smeny, tym)]
        historie = vytvor_historii(nemocnice, [])
        for jmeno in tym:
            historie[jmeno].append((smeny[0].cislo_dne, smeny[0].typ_smeny))

        vysledky.put(("stav", id_p, pid, "PRACUJE", projito["pocet"]))

        def projdi(index):
            if stop.is_set():
                return

            if not bezi.is_set():
                vysledky.put(("stav", id_p, pid, "PAUZA", projito["pocet"]))
                bezi.wait()
                if stop.is_set():
                    return
                vysledky.put(("stav", id_p, pid, "PRACUJE", projito["pocet"]))

            if index == len(smeny):
                skore = spocitej_preference(nemocnice, rozpis)
                with zamek:
                    if stop.is_set():
                        return
                    pocet_reseni.value += 1
                    cislo = pocet_reseni.value
                    if limit is not None and cislo >= limit:
                        stop.set()

                if limit is not None or cislo <= 50:
                    vysledky.put(("reseni", cislo, skore, list(rozpis)))
                return

            smena = smeny[index]
            for novy_tym in platne_tymy(nemocnice, smena, dostupni_pro_smeny[index], historie):
                if stop.is_set():
                    return

                projito["pocet"] += 1
                if projito["pocet"] % 10000 == 0:
                    vysledky.put(("stav", id_p, pid, "PRACUJE", projito["pocet"]))

                rozpis.append((smena.cislo_dne, smena.typ_smeny, novy_tym))
                for jmeno in novy_tym:
                    historie[jmeno].append((smena.cislo_dne, smena.typ_smeny))

                if lze_dohnat_minima(nemocnice, smena, historie):
                    projdi(index + 1)

                for jmeno in novy_tym:
                    historie[jmeno].pop()
                rozpis.pop()

        if lze_dohnat_minima(nemocnice, smeny[0], historie):
            projdi(1)

    vysledky.put(("stav", id_p, pid, "HOTOVO", projito["pocet"]))
