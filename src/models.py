DNY_TYDNE = ("Po", "Út", "St", "Čt", "Pá", "So", "Ne")


class ChybaKonfigurace(Exception):
    """Vlastní výjimka pro neplatný vstup."""
    pass


class OmezeniSmen:
    def __init__(self, od_dne, do_dne, povolene_smeny):
        self.od_dne = od_dne
        self.do_dne = do_dne
        self.povolene_smeny = set(povolene_smeny)

    def plati_pro_den(self, cislo_dne):
        return self.od_dne <= cislo_dne <= self.do_dne


class ZakazanaDvojice:
    def __init__(self, prvni_lekar, druhy_lekar, kdy_plati="vzdy"):
        self.prvni_lekar = prvni_lekar
        self.druhy_lekar = druhy_lekar
        self.kdy_plati = kdy_plati

    def plati_pro_den(self, je_vikend):
        match self.kdy_plati:
            case "vzdy":
                return True
            case "vsedni":
                return not je_vikend
            case "vikend":
                return je_vikend
            case _:
                return False


class Smena:
    def __init__(self, cislo_dne, typ_smeny, potrebny_pocet_lekaru, den_v_tydnu, cislo_tydne):
        self.cislo_dne = cislo_dne
        self.typ_smeny = typ_smeny
        self.potrebny_pocet_lekaru = potrebny_pocet_lekaru
        self.den_v_tydnu = den_v_tydnu
        self.je_vikend = den_v_tydnu >= 5
        self.cislo_tydne = cislo_tydne

    def vypis_popis(self):
        if self.typ_smeny == "den":
            nazev_smeny = "DEN"
        else:
            nazev_smeny = "NOC"
        nazev_dne = DNY_TYDNE[self.den_v_tydnu]
        return f"Den {self.cislo_dne} ({nazev_dne}) {nazev_smeny}"


class Lekar:
    def __init__(self, jmeno, kvalifikace=None, povolene_smeny=None, dny_volna=None, volne_dny_v_tydnu=None,
                 vyjimky_kdy_muze=None, casova_omezeni=None, min_smen_celkem=None, max_smen_celkem=None,
                 min_smen_za_tyden=None, max_smen_za_tyden=None, min_dennich_smen_za_tyden=None, max_dnu_za_sebou=None,
                 zakaz_dvou_nocnich_za_sebou=False, musi_slouzit_s_nekym_z=None, preferovana_smena=None):
        self.jmeno = jmeno

        if kvalifikace is None:
            self.kvalifikace = set()
        else:
            self.kvalifikace = set(kvalifikace)

        if povolene_smeny is None:
            self.povolene_smeny = {"den", "noc"}
        else:
            self.povolene_smeny = set(povolene_smeny)

        if dny_volna is None:
            self.dny_volna = set()
        else:
            self.dny_volna = set(dny_volna)

        if volne_dny_v_tydnu is None:
            self.volne_dny_v_tydnu = set()
        else:
            self.volne_dny_v_tydnu = set(volne_dny_v_tydnu)

        if vyjimky_kdy_muze is None:
            self.vyjimky_kdy_muze = set()
        else:
            self.vyjimky_kdy_muze = set(vyjimky_kdy_muze)

        if casova_omezeni is None:
            self.casova_omezeni = []
        else:
            self.casova_omezeni = list(casova_omezeni)

        self.min_smen_celkem = min_smen_celkem
        self.max_smen_celkem = max_smen_celkem
        self.min_smen_za_tyden = min_smen_za_tyden
        self.max_smen_za_tyden = max_smen_za_tyden
        self.min_dennich_smen_za_tyden = min_dennich_smen_za_tyden
        self.max_dnu_za_sebou = max_dnu_za_sebou
        self.zakaz_dvou_nocnich_za_sebou = zakaz_dvou_nocnich_za_sebou

        if musi_slouzit_s_nekym_z is None:
            self.musi_slouzit_s_nekym_z = set()
        else:
            self.musi_slouzit_s_nekym_z = set(musi_slouzit_s_nekym_z)

        self.preferovana_smena = preferovana_smena

    def je_dostupny(self, smena):
        if smena.typ_smeny not in self.povolene_smeny:
            return False

        for omezeni in self.casova_omezeni:
            if omezeni.plati_pro_den(smena.cislo_dne):
                if smena.typ_smeny not in omezeni.povolene_smeny:
                    return False

        if smena.cislo_dne in self.dny_volna:
            return False

        if smena.den_v_tydnu in self.volne_dny_v_tydnu:
            if smena.cislo_dne not in self.vyjimky_kdy_muze:
                return False

        return True

    def muze_nastoupit_na_smenu(self, smena, odpracovane_smeny, max_smen_za_den, zakaz_denni_po_nocni):
        cislo_dne = smena.cislo_dne

        # kolik směn už lékař má ve stejný den
        pocet_smen_dnes = 0
        for odpracovany_den, odpracovany_typ in odpracovane_smeny:
            if odpracovany_den == cislo_dne:
                pocet_smen_dnes = pocet_smen_dnes + 1

        if pocet_smen_dnes >= max_smen_za_den:
            return False

        # kontrola, jestli měl lékař včera noční směnu
        mel_vcera_nocni = False
        for odpracovany_den, odpracovany_typ in odpracovane_smeny:
            if odpracovany_den == cislo_dne - 1 and odpracovany_typ == "noc":
                mel_vcera_nocni = True

        if zakaz_denni_po_nocni and smena.typ_smeny == "den" and mel_vcera_nocni:
            return False

        if self.zakaz_dvou_nocnich_za_sebou and smena.typ_smeny == "noc" and mel_vcera_nocni:
            return False

        # celkový limit směn
        if self.max_smen_celkem is not None:
            if len(odpracovane_smeny) >= self.max_smen_celkem:
                return False

        # týdenní limit směn
        if self.max_smen_za_tyden is not None:
            pocet_v_tydnu = 0
            for odpracovany_den, odpracovany_typ in odpracovane_smeny:
                tyden_zaznamu = ((odpracovany_den - 1) // 7) + 1
                if tyden_zaznamu == smena.cislo_tydne:
                    pocet_v_tydnu = pocet_v_tydnu + 1
            if pocet_v_tydnu >= self.max_smen_za_tyden:
                return False

        # maximální počet dní v kuse (počítáme, jen když tento den ještě nesloužil)
        if self.max_dnu_za_sebou is not None and pocet_smen_dnes == 0:
            odpracovane_dny = set()
            for odpracovany_den, odpracovany_typ in odpracovane_smeny:
                odpracovane_dny.add(odpracovany_den)

            pocet_dnu_za_sebou = 1
            kontrolovany_den = cislo_dne - 1
            while kontrolovany_den in odpracovane_dny:
                pocet_dnu_za_sebou = pocet_dnu_za_sebou + 1
                kontrolovany_den = kontrolovany_den - 1

            if pocet_dnu_za_sebou > self.max_dnu_za_sebou:
                return False

        return True


class Nemocnice:
    def __init__(self, nazev, pocet_dnu, prvni_den_v_tydnu, pocet_lekaru_den, pocet_lekaru_noc, pocet_lekaru_vikend_den,
                 pocet_lekaru_vikend_noc, max_smen_za_den, zakaz_denni_po_nocni, povinne_kvalifikace, zakazane_dvojice,
                 lekari):
        self.nazev = nazev
        self.pocet_dnu = pocet_dnu
        self.prvni_den_v_tydnu = prvni_den_v_tydnu
        self.pocet_lekaru_den = pocet_lekaru_den
        self.pocet_lekaru_noc = pocet_lekaru_noc
        self.pocet_lekaru_vikend_den = pocet_lekaru_vikend_den
        self.pocet_lekaru_vikend_noc = pocet_lekaru_vikend_noc
        self.max_smen_za_den = max_smen_za_den
        self.zakaz_denni_po_nocni = zakaz_denni_po_nocni
        self.povinne_kvalifikace = dict(povinne_kvalifikace)
        self.zakazane_dvojice = list(zakazane_dvojice)
        self.lekari = list(lekari)

        # slovník pro rychlé vyhledání lékaře podle jména
        self.lekari_podle_jmena = {}
        for lekar in self.lekari:
            self.lekari_podle_jmena[lekar.jmeno] = lekar

    def vytvor_smeny(self):
        smeny = []
        for cislo_dne in range(1, self.pocet_dnu + 1):
            den_v_tydnu = (self.prvni_den_v_tydnu + cislo_dne - 1) % 7
            je_vikend = den_v_tydnu >= 5
            cislo_tydne = ((cislo_dne - 1) // 7) + 1

            if je_vikend:
                pocet_den = self.pocet_lekaru_vikend_den
                pocet_noc = self.pocet_lekaru_vikend_noc
            else:
                pocet_den = self.pocet_lekaru_den
                pocet_noc = self.pocet_lekaru_noc

            smena_den = Smena(cislo_dne, "den", pocet_den, den_v_tydnu, cislo_tydne)
            smena_noc = Smena(cislo_dne, "noc", pocet_noc, den_v_tydnu, cislo_tydne)
            smeny.append(smena_den)
            smeny.append(smena_noc)
        return smeny

    def najdi_lekare(self, jmeno):
        return self.lekari_podle_jmena.get(jmeno)
