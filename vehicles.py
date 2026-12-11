# -*- coding: utf-8 -*-
"""Catálogo base de montadoras/modelos vendidos no Brasil + importação de parâmetros do usuário."""
import csv
import os

from util import avaliar_formula, ler_json, pasta_usuario, salvar_json

CATALOGO = {
 "Audi": ["A1", "A3", "A4", "A5", "A6", "Q2", "Q3", "Q5", "Q7", "Q8", "TT", "e-tron"],
 "BMW": ["Série 1", "Série 3", "Série 5", "X1", "X3", "X5", "X6", "Z4", "iX", "i4"],
 "BYD": ["Dolphin", "Dolphin Mini", "Seal", "Song Plus", "Song Pro", "Yuan Plus", "Tan", "King", "Han"],
 "Caoa Chery": ["Arrizo 5", "Arrizo 6", "Tiggo 2", "Tiggo 3x", "Tiggo 5x", "Tiggo 7", "Tiggo 8", "iCar"],
 "Chevrolet": ["Agile", "Astra", "Blazer", "Bolt", "Camaro", "Captiva", "Celta", "Classic", "Cobalt", "Corsa",
               "Cruze", "Cruze Sport6", "Equinox", "Meriva", "Montana", "Onix", "Onix Plus", "Prisma", "S10",
               "Silverado", "Sonic", "Spin", "Tracker", "Trailblazer", "Vectra", "Zafira"],
 "Chrysler": ["300C", "Town & Country", "PT Cruiser"],
 "Citroën": ["Aircross", "Basalt", "Berlingo", "C3", "C3 Aircross", "C4 Cactus", "C4 Lounge", "C4 Pallas",
             "C5", "Jumper", "Jumpy", "Xsara Picasso"],
 "Dodge": ["Journey", "Dakota", "Challenger", "Charger"],
 "Fiat": ["147", "500", "Argo", "Bravo", "Cronos", "Doblò", "Ducato", "Fastback", "Fiorino", "Freemont",
          "Grand Siena", "Idea", "Linea", "Mobi", "Palio", "Palio Weekend", "Pulse", "Punto", "Siena", "Strada",
          "Titano", "Toro", "Uno"],
 "Ford": ["Bronco Sport", "Courier", "EcoSport", "Edge", "Escort", "F-250", "Fiesta", "Focus", "Fusion", "Ka",
          "Ka Sedan", "Maverick", "Mondeo", "Mustang", "Ranger", "Territory", "Transit"],
 "GWM": ["Haval H6", "Ora 03", "Poer"],
 "Honda": ["Accord", "City", "City Hatchback", "Civic", "CR-V", "Fit", "HR-V", "WR-V", "ZR-V"],
 "Hyundai": ["Azera", "Creta", "Elantra", "HB20", "HB20S", "HB20X", "HR", "i30", "ix35", "Kona", "Santa Fe",
             "Sonata", "Tucson", "Veloster"],
 "JAC": ["J2", "J3", "J5", "J6", "T40", "T50", "T60", "E-JS1", "iEV20"],
 "Jaguar": ["E-Pace", "F-Pace", "F-Type", "XE", "XF", "I-Pace"],
 "Jeep": ["Avenger", "Cherokee", "Commander", "Compass", "Gladiator", "Grand Cherokee", "Renegade", "Wrangler"],
 "Kia": ["Bongo", "Carnival", "Cerato", "Niro", "Optima", "Picanto", "Sorento", "Soul", "Sportage", "Stonic"],
 "Land Rover": ["Defender", "Discovery", "Discovery Sport", "Freelander", "Range Rover", "Range Rover Evoque",
                "Range Rover Sport", "Range Rover Velar"],
 "Lexus": ["CT", "ES", "IS", "NX", "RX", "UX"],
 "Lifan": ["320", "530", "620", "X60", "Foison"],
 "Mercedes-Benz": ["Classe A", "Classe B", "Classe C", "Classe E", "CLA", "GLA", "GLB", "GLC", "GLE", "Sprinter"],
 "Mini": ["Cooper", "Cooper S", "Countryman", "Clubman", "John Cooper Works"],
 "Mitsubishi": ["ASX", "Eclipse Cross", "L200 Triton", "Lancer", "Outlander", "Pajero Full", "Pajero Sport",
                "Pajero TR4"],
 "Nissan": ["Frontier", "Kicks", "Leaf", "Livina", "March", "Sentra", "Tiida", "Versa", "X-Trail"],
 "Peugeot": ["106", "206", "207", "208", "2008", "3008", "307", "308", "408", "5008", "Boxer", "Expert", "Partner"],
 "Porsche": ["911", "Cayenne", "Macan", "Panamera", "Taycan", "718"],
 "RAM": ["1500", "2500", "Rampage", "Classic"],
 "Renault": ["Captur", "Clio", "Duster", "Duster Oroch", "Fluence", "Kangoo", "Kardian", "Kwid", "Logan",
             "Master", "Megane", "Oroch", "Sandero", "Sandero Stepway", "Symbol"],
 "Subaru": ["Forester", "Impreza", "Legacy", "Outback", "WRX", "XV"],
 "Suzuki": ["Grand Vitara", "Jimny", "S-Cross", "Swift", "SX4", "Vitara"],
 "Toyota": ["Bandeirante", "Camry", "Corolla", "Corolla Cross", "Etios", "Hilux", "Prius", "RAV4", "SW4", "Yaris"],
 "Troller": ["T4", "Pantanal"],
 "Volkswagen": ["Amarok", "Fox", "Fusca", "Gol", "Golf", "Jetta", "Kombi", "Nivus", "Parati", "Passat", "Polo",
                "Santana", "Saveiro", "SpaceFox", "T-Cross", "Taos", "Tiguan", "Touareg", "Up!", "Virtus", "Voyage"],
 "Volvo": ["C30", "S60", "S80", "V40", "V60", "XC40", "XC60", "XC90", "EX30"],
}

CAMPOS = ["montadora", "modelo", "ano_inicio", "ano_fim", "nome", "header", "comando", "formula", "unidade", "min", "max"]


def _f_extra():
    return os.path.join(pasta_usuario(), "catalogo_extra.json")


def _f_param():
    return os.path.join(pasta_usuario(), "parametros_importados.json")


def catalogo():
    cat = {k: list(v) for k, v in CATALOGO.items()}
    for m, mods in ler_json(_f_extra(), {}).items():
        cat.setdefault(m, [])
        for x in mods:
            if x not in cat[m]:
                cat[m].append(x)
        cat[m].sort()
    return dict(sorted(cat.items()))


def montadoras():
    return list(catalogo().keys())


def modelos(montadora):
    return catalogo().get(montadora, [])


def parametros():
    return ler_json(_f_param(), [])


def _int(v):
    try:
        return int(str(v).strip())
    except Exception:
        return None


def aplica(p, montadora, modelo, ano):
    if p.get("montadora") and p["montadora"].lower() != (montadora or "").lower():
        return False
    if p.get("modelo") and p["modelo"].lower() != (modelo or "").lower():
        return False
    a = _int(ano)
    ai, af = _int(p.get("ano_inicio")), _int(p.get("ano_fim"))
    if a is not None and ((ai and a < ai) or (af and a > af)):
        return False
    return True


def parametros_do_veiculo(montadora, modelo, ano):
    return [p for p in parametros() if aplica(p, montadora, modelo, ano)]


def _normalizar(linha):
    p = {c: str(linha.get(c, "") or "").strip() for c in CAMPOS}
    p["header"] = p["header"] or "7E0"
    p["comando"] = p["comando"].replace(" ", "").upper()
    return p


def importar(caminho):
    """Importa JSON (lista/objeto com 'parametros' e/ou 'catalogo') ou CSV. Retorna (n_param, n_modelos)."""
    linhas, extra = [], {}
    if caminho.lower().endswith(".json"):
        dados = ler_json(caminho, None)
        if dados is None:
            raise ValueError("JSON inválido")
        if isinstance(dados, list):
            linhas = dados
        else:
            linhas = dados.get("parametros", [])
            extra = dados.get("catalogo", {})
    else:
        with open(caminho, "r", encoding="utf-8-sig", newline="") as f:
            texto = f.read()
        delim = ";" if texto.split("\n", 1)[0].count(";") >= texto.split("\n", 1)[0].count(",") else ","
        linhas = list(csv.DictReader(texto.splitlines(), delimiter=delim))
    atuais = parametros()
    chaves = {(p["montadora"], p["modelo"], p["nome"], p["comando"]) for p in atuais}
    n_par = n_mod = 0
    for l in linhas:
        p = _normalizar({(k or "").strip().lower(): v for k, v in l.items()})
        if not p["comando"]:
            if p["montadora"] and p["modelo"]:
                extra.setdefault(p["montadora"], []).append(p["modelo"])
            continue
        try:
            avaliar_formula(p["formula"] or "A", [1, 2, 3, 4, 5, 6, 7, 8])
        except Exception:
            continue
        k = (p["montadora"], p["modelo"], p["nome"], p["comando"])
        if p["nome"] and k not in chaves:
            atuais.append(p)
            chaves.add(k)
            n_par += 1
    if extra:
        cat = ler_json(_f_extra(), {})
        for m, mods in extra.items():
            lst = cat.setdefault(m, [])
            for x in mods:
                if x not in lst and x not in CATALOGO.get(m, []):
                    lst.append(x)
                    n_mod += 1
        salvar_json(_f_extra(), cat)
    salvar_json(_f_param(), atuais)
    return n_par, n_mod


def exportar_modelo_csv(caminho):
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(CAMPOS)
        w.writerow(["EXEMPLO", "Modelo X", "2015", "2024", "EXEMPLO - Temp. óleo (substitua)", "7E0", "221234",
                    "A-40", "°C", "-40", "215"])
