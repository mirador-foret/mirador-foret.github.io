# Envoie les notifications : petits mots à vérifier (propriétaire) et nouvelles vidéos (amis).
import base64, json, os, subprocess, urllib.request
from datetime import datetime, timezone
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

if __name__ == "__main__":
    if not CLE: print("Cle MIRADOR_PUSH absente"); raise SystemExit(0)
    depuis = os.environ.get("DEPUIS")
    if depuis is None:
        depuis = subprocess.run(["gh", "run", "list", "--workflow", "prevenir.yml", "--status", "success", "--limit", "1", "--json", "createdAt", "--jq", '.[0].createdAt // ""'], capture_output=True, text=True, check=True).stdout.strip()
    fin = datetime.now(timezone.utc); deb = t(depuis) if depuis else fin
    j = json.load(open("data.json")); cams = {c["id"]: c.get("name", "") for c in j["cams"]}
    noms = {p["id"]: f'{p["animal"]}, {cams.get(p["cam"], "")}' for p in j["passages"]}
    mots = [d["fields"]["video"]["stringValue"] for d in lire("alertes") if t(d["fields"]["le"]["timestampValue"]) > deb]
    sorties = [p for p in j["passages"] if p.get("pub") and deb < t(p["pub"]) <= fin]
    print("depuis", deb, ":", len(mots), "petits mots,", len(sorties), "videos sorties")
    if "[essai]" in os.environ.get("MSG", ""):
        envoyer("chefs", {"t": "🔔 Mirador : ça marche !", "b": "Tu recevras un message ici à chaque nouveau petit mot.", "u": "/moi.html", "g": "essai"})
    if mots:
        v = list(dict.fromkeys(noms.get(x, "une vidéo") for x in mots))[:3]
        envoyer("chefs", {"t": "💬 Nouveau petit mot" if len(mots) == 1 else f"💬 {len(mots)} nouveaux petits mots", "b": "Sous : " + " ; ".join(v) + ". À vérifier.", "u": "/moi.html", "g": "mots"})
    if sorties:
        a = " et ".join(dict.fromkeys(p["animal"] for p in sorties))
        envoyer("abonnes", {"t": "🎬 Nouvelle vidéo sur Mirador !", "b": f"{a} : viens voir qui est passé cette nuit !" if len(sorties) == 1 else f"{a}, en {len(sorties)} vidéos : viens voir !", "u": "/", "g": "video"})
