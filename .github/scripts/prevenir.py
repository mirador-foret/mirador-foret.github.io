# Envoie les notifications : petits mots à vérifier (propriétaire) et nouvelles vidéos (amis).
import base64, json, os, subprocess, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pywebpush import webpush, WebPushException
CLE = os.environ.get("MIRADOR_PUSH", "").strip()
SITE = "https://mirador-foret.github.io"
BASE = os.environ.get("BASE", "https://firestore.googleapis.com/v1/projects/mirador-foret/databases/(default)/documents")
d64 = lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
t = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")[:19] + (s[19:] if s[19:] and s[19] in "+-" else "+00:00"))

def lire(nom):
    docs, jeton = [], ""
    while True:
        r = json.load(urllib.request.urlopen(f"{BASE}/{nom}?pageSize=300&key=AIzaSyB_jV6M64TWqUPWZmAPOhw6o20vKcFlTX0{jeton}", timeout=30))
        docs += r.get("documents", [])
        if not r.get("nextPageToken"): return docs
        jeton = "&pageToken=" + r["nextPageToken"]

def ouvrir(s):
    p, iv, c = map(d64, s.split("."))
    k = ec.derive_private_key(int.from_bytes(d64(CLE), "big"), ec.SECP256R1())
    return json.loads(AESGCM(k.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), p))).decrypt(iv, c, None))

def envoyer(liste, m):
    ok = ko = 0
    for d in lire(liste):
        try:
            webpush(ouvrir(d["fields"]["s"]["stringValue"]), json.dumps(m), vapid_private_key=CLE, vapid_claims={"sub": SITE}, ttl=43200, headers={"Urgency": "high"}, timeout=20); ok += 1
        except WebPushException as e: ko += 1; print("envoi refuse", e.response.status_code if e.response is not None else "?")
        except Exception as e: ko += 1; print("abonnement illisible", type(e).__name__)
    print(f"{liste} : {ok} envoyes, {ko} rates")

ATTENTE = 100 * 60  # GitHub passe environ toutes les 30 minutes : si une sortie approche, on l'attend sur place.
maintenant = lambda: datetime.now(timezone.utc)

def donnees(frais=False):
    if frais:
        try: return json.load(urllib.request.urlopen(f"{SITE}/data.json?t={int(time.time())}", timeout=20))
        except Exception as e: print("data.json du site illisible", type(e).__name__)
    return json.load(open("data.json"))

def passage(j, deb_mots, deb_videos, fin):
    cams = {c["id"]: c.get("name", "") for c in j["cams"]}
    noms = {p["id"]: f'{p["animal"]}, {cams.get(p["cam"], "")}' for p in j["passages"]}
    mots = [d["fields"]["video"]["stringValue"] for d in lire("alertes") if deb_mots < t(d["fields"]["le"]["timestampValue"]) <= fin]
    sorties = [p for p in j["passages"] if p.get("pub") and deb_videos < t(p["pub"]) <= fin]
    print(fin.strftime("%H:%M:%S"), ":", len(mots), "petits mots,", len(sorties), "videos sorties", flush=True)
    if sorties:
        n = len(sorties)
        envoyer("abonnes", {"t": "🎬 Nouvelle vidéo sur Mirador !" if n == 1 else f"🎬 {n} nouvelles vidéos sur Mirador !", "b": "Qui est passé devant la caméra ? Viens deviner !", "u": "/", "g": "video"})
    if mots:
        v = list(dict.fromkeys(noms.get(x, "une vidéo") for x in mots))[:3]
        envoyer("chefs", {"t": "💬 Nouveau petit mot" if len(mots) == 1 else f"💬 {len(mots)} nouveaux petits mots", "b": "Sous : " + " ; ".join(v) + ". À vérifier.", "u": "/moi.html", "g": "mots"})

def prochaine(j, fin):
    x = [t(p["pub"]) for p in j["passages"] if p.get("pub") and t(p["pub"]) > fin]
    return (min(x) - fin).total_seconds() if x else None

def tourne(depuis):
    # "depuis" est la fin du passage precedent : tout ce qui est sorti avant a deja ete annonce.
    fin = maintenant(); deb = t(depuis) if depuis else fin; j = donnees()
    passage(j, deb - timedelta(seconds=30), deb, fin)
    while (r := prochaine(j, fin)) is not None and r <= ATTENTE:
        time.sleep(min(300, r + 2)); avant, fin = fin, maintenant(); j = donnees(True)
        try: passage(j, avant, avant, fin)
        except urllib.error.URLError as e: print("base illisible, on reessaie", e); fin = avant

if __name__ == "__main__":
    if not CLE: print("Cle MIRADOR_PUSH absente"); raise SystemExit(0)
    if "[essai]" in os.environ.get("MSG", ""):
        envoyer("chefs", {"t": "🔔 Mirador : ça marche !", "b": "Tu recevras un message ici à chaque nouveau petit mot.", "u": "/moi.html", "g": "essai"})
    tourne(subprocess.run(["gh", "run", "list", "--workflow", "prevenir.yml", "--status", "success", "--limit", "1", "--json", "updatedAt", "--jq", '.[0].updatedAt // ""'], capture_output=True, text=True, check=True).stdout.strip())
