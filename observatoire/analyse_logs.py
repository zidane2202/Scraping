import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

LOG_RE = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<ts>[^\]]+)\]\s+'
    r'"(?P<method>\S+)\s+(?P<path>\S+)\s+HTTP/[^"]+"\s+'
    r'(?P<status>\d{3})\s+(?P<size>\d+)\s+"(?P<referer>[^"]*)"\s+"(?P<ua>[^"]*)"'
)


def _parse_date(ts: str) -> datetime | None:
    for fmt in ("%d/%b/%Y:%H:%M:%S %z", "%d/%b/%Y:%H:%M:%S"):
        try:
            return datetime.strptime(ts, fmt)
        except ValueError:
            continue
    return None


def analyser_journal(log_path: Path) -> dict:
    """Analyse un journal d'accès et identifie le robot responsable d'un pic de trafic."""
    if not log_path.exists():
        return {"erreur": f"Fichier introuvable : {log_path}"}

    par_acteur = defaultdict(
        lambda: {
            "nb_requetes": 0,
            "statuts": Counter(),
            "paths": Counter(),
            "par_seconde": Counter(),
            "par_minute": Counter(),
            "debut": None,
            "fin": None,
        }
    )

    total_lignes = 0
    with log_path.open("r", encoding="utf-8", errors="replace") as f:
        for ligne in f:
            m = LOG_RE.match(ligne.strip())
            if not m:
                continue
            total_lignes += 1
            ip, ua, path = m.group("ip"), m.group("ua"), m.group("path")
            status = int(m.group("status"))
            dt = _parse_date(m.group("ts"))

            info = par_acteur[(ip, ua)]
            info["nb_requetes"] += 1
            info["statuts"][status] += 1
            info["paths"][path] += 1
            if dt:
                info["par_seconde"][dt.strftime("%Y-%m-%d %H:%M:%S")] += 1
                info["par_minute"][dt.strftime("%Y-%m-%d %H:%M")] += 1
                if info["debut"] is None or dt < info["debut"]:
                    info["debut"] = dt
                if info["fin"] is None or dt > info["fin"]:
                    info["fin"] = dt

    acteurs = []
    for (ip, ua), info in par_acteur.items():
        prefixes = Counter(
            "/" + p.strip("/").split("/")[0] if p.strip("/") else "/"
            for p in info["paths"].elements()
        )
        acteurs.append(
            {
                "ip": ip,
                "user_agent": ua,
                "nb_requetes": info["nb_requetes"],
                "nb_429": info["statuts"].get(429, 0),
                "debut": info["debut"].isoformat() if info["debut"] else "",
                "fin": info["fin"].isoformat() if info["fin"] else "",
                "debit_max_req_s": max(info["par_seconde"].values()) if info["par_seconde"] else 0,
                "debit_max_req_min": max(info["par_minute"].values()) if info["par_minute"] else 0,
                "prefixes_vises": prefixes.most_common(5),
                "top_pages": info["paths"].most_common(5),
            }
        )

    acteurs.sort(key=lambda a: (-a["nb_requetes"], -a["debit_max_req_s"]))

    return {
        "total_lignes": total_lignes,
        "robot_incident": acteurs[0] if acteurs else None,
        "top_acteurs": acteurs[:5],
        "mesures_protection": [
            "Limitation de débit par IP (ex. Nginx limit_req) avec renvoi HTTP 429 + Retry-After et bannissement temporaire (fail2ban) en cas de récidive.",
            "Filtrage des robots abusifs : vérification reverse DNS (FCrDNS) des User-Agents revendiquant un moteur d'indexation connu et blocage des agents non identifiés agressifs.",
            "Mise en cache HTTP des pages publiques du catalogue (Nginx/Varnish) et alerting temps réel sur les pics de requêtes/seconde et de réponses 429.",
        ],
    }